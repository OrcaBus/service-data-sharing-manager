#!/usr/bin/env python3

"""
Job model, used to for job management
"""
# Standard imports
import re
import typing
from typing import List, Dict, TypedDict, Self, Annotated, NotRequired
from os import environ
from typing import Optional, ClassVar
from dyntastic import Dyntastic
from fastapi.encoders import jsonable_encoder
from pydantic import Field, BaseModel, ConfigDict, model_validator, computed_field
from datetime import datetime, timedelta, timezone

# Layer imports
from fastapi_tools import QueryPaginatedResponse

# Layer imports
from data_sharing_tools.utils.models import SecondaryAnalysisDataType

# Util imports
from . import JobStatusType, DataType, PrimaryDataPathPrefixType, SecondaryAnalysisPathPrefixType
from ..utils import (
    to_camel, get_ulid, get_packaging_endpoint_url, get_s3_packaging_prefix, to_snake
)
from ..globals import PACKAGE_CONTEXT_PREFIX


class WorkflowFileFilter(BaseModel):
    """
    A single file filter for a workflow, a file is kept if its s3 key matches (re.search) the regex
    i.e r"\\.vcf\\.gz$"
    The optional description explains what the matching files are, it is shown in the report
    """
    regex: str
    description: Optional[str] = None

    @model_validator(mode="after")
    def validate_regex(self) -> Self:
        if not self.regex:
            raise ValueError("Regex patterns must not be empty, an empty pattern matches every file")
        try:
            re.compile(self.regex)
        except re.error as e:
            raise ValueError(f"Invalid regex '{self.regex}': {e}")
        return self


class WorkflowFileFilterDict(TypedDict):
    regex: str
    description: NotRequired[str]


class PackageRequestBase(BaseModel):
    library_id_list: Optional[List[str]] = None
    subject_id_list: Optional[List[str]] = None
    individual_id_list: Optional[List[str]] = None
    project_id_list: Optional[List[str]] = None
    instrument_run_id_list: Optional[List[str]] = None
    portal_run_id_list: Optional[List[str]] = None
    portal_run_id_exclusion_list: Optional[List[str]] = None
    data_type_list: Optional[List[DataType]] = None
    secondary_analysis_type_list: Optional[List[SecondaryAnalysisDataType]] = None
    defrost_archived_fastqs: Optional[bool] = None
    workflow_filters: Optional[Dict[str, Annotated[List[WorkflowFileFilter], Field(min_length=1)]]] = None
    primary_data_path_prefix: Optional[PrimaryDataPathPrefixType] = "fastq"
    secondary_analysis_path_prefix: Optional[SecondaryAnalysisPathPrefixType] = "secondary-analysis"

    @model_validator(mode="after")
    def validate_single_metadata_object(self) -> Self:
        if (
                len(
                    list(filter(
                        lambda attr_iter_: attr_iter_ is not None,
                        [self.library_id_list, self.subject_id_list, self.individual_id_list, self.project_id_list]
                    ))
                ) > 1
        ):
            raise ValueError("Expected only one of library_id_list, subject_id_list, individual_id_list, or project_id_list to be set.")
        return self

    # Ensure that the secondary analysis and primary data prefixes do not match
    # If both data types are set
    @model_validator(mode="after")
    def check_prefixes(self) -> Self:
        # If no data types are specified, there is nothing to validate here
        if not self.data_type_list:
            return self

        if (
                (
                        "fastq" in self.data_type_list and "secondaryAnalysis" in self.data_type_list
                ) and
                (
                        self.primary_data_path_prefix == self.secondary_analysis_path_prefix
                )
        ):
            raise ValueError(
                "If both fastq and secondaryAnalysis are set in the data type list, "
                "primaryDataPathPrefix and secondaryAnalysisPathPrefix values cannot be the same"
            )
        return self

class PackageRequestCreate(PackageRequestBase):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    # Set keys to camel case
    @model_validator(mode='before')
    def convert_keys_to_camel(cls, values):
        return {to_camel(k): v for k, v in values.items()}

    def model_dump(self, **kwargs) -> 'PackageRequestResponseDict':
        # Wrap model dump in jsonable_encoder
        # Handles the conversion of enums to strings
        return jsonable_encoder(
            PackageRequestResponse(**dict(super().model_dump(**kwargs))).model_dump(
                **kwargs
            )
        )


class PackageRequestResponseDict(TypedDict):
    libraryIdList: Optional[List[str]]
    subjectIdList: Optional[List[str]]
    individualIdList: Optional[List[str]]
    projectIdList: Optional[List[str]]
    instrumentRunIdList: Optional[List[str]]
    portalRunIdList: Optional[List[str]]
    portalRunIdExclusionList: Optional[List[str]]
    dataTypeList: Optional[List[DataType]]
    secondaryAnalysisTypeList: Optional[List[SecondaryAnalysisDataType]]
    defrostArchivedFastqs: Optional[bool]
    workflowFilters: Optional[Dict[str, List[WorkflowFileFilterDict]]]
    primaryDataPathPrefix: Optional[PrimaryDataPathPrefixType]
    secondaryAnalysisPathPrefix: Optional[SecondaryAnalysisPathPrefixType]


class PackageRequestResponse(PackageRequestBase):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    def model_dump(self, **kwargs) -> PackageRequestResponseDict:
        if 'by_alias' not in kwargs:
            kwargs = kwargs.copy()
            kwargs['by_alias'] = True
        if 'exclude_none' not in kwargs:
            kwargs = kwargs.copy()
            kwargs['exclude_none'] = True
        return super().model_dump(**kwargs)


class PackageBase(BaseModel):
    """
    Base class for the package
    """
    # Package name must not contain any spaces or special characters
    package_name: str = Field(pattern=r"^[A-Za-z][\w\.+_-]+$")
    package_request: PackageRequestBase


class PackageOrcabusId(BaseModel):
    # fqr.ABCDEFGHIJKLMNOP
    # BCLConvert Metadata attributes
    id: str = Field(default_factory=lambda: f"{PACKAGE_CONTEXT_PREFIX}.{get_ulid()}")


class PackageWithId(PackageBase, PackageOrcabusId):
    """
    Order class inheritance this way to ensure that the id field is set first
    """
    # We also have the steps execution id as an attribute to add
    package_s3_sharing_prefix: str = Field(default_factory=lambda data: get_s3_packaging_prefix(data['id']))
    steps_execution_arn: Optional[str] = None
    status: JobStatusType = Field(default='PENDING')
    request_time: datetime = Field(default_factory=datetime.now)
    completion_time: Optional[datetime] = None
    deprecated_time: Optional[datetime] = None


class PackageResponseDict(TypedDict):
    id: str
    packageName: str
    stepsExecutionArn: str
    status: JobStatusType
    requestTime: datetime
    completionTime: Optional[datetime]
    deprecatedTime: Optional[datetime]
    hasExpired: bool
    hasDeprecated: bool


class PackageResponse(PackageWithId):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    package_request: PackageRequestResponse

    @computed_field
    def has_expired(self) -> bool:
        return (
            True if PackageData.get(self.id).is_expired()
            else False
        )

    @computed_field
    def has_deprecated(self) -> bool:
        return (
            True if self.deprecated_time is not None
            else False
        )

    # Set the model_dump method response
    def model_dump(self, **kwargs) -> PackageResponseDict:
        kwargs = kwargs.copy()

        # Check if exclude is set
        # If not, we exclude the package_request body, it may be
        # too large to return on the API, but we store it in our database.
        # Users can list specific items in the package request using specific endpoints.
        if "exclude" not in kwargs:
            kwargs["exclude"] = {"package_request", "package_s3_sharing_prefix"}

        # Check if by_alias is set
        if "by_alias" not in kwargs:
            kwargs["by_alias"] = True

        return jsonable_encoder(super().model_dump(**kwargs))


class PackageCreate(PackageBase):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True
    )

    package_request: PackageRequestCreate

    # Set keys to camel case
    @model_validator(mode='before')
    def convert_keys_to_camel(cls, values):
        return {to_camel(k): v for k, v in values.items()}

    if typing.TYPE_CHECKING:
        def model_dump(self, **kwargs) -> 'Self':
            pass


class PackageData(PackageWithId, Dyntastic):
    """
    The job data object
    """
    __table_name__ = environ['DYNAMODB_PACKAGING_JOB_TABLE_NAME']
    __table_host__ = environ['DYNAMODB_HOST']
    __hash_key__ = "id"

    @model_validator(mode='before')
    def convert_keys_to_snake_case(cls, values):
        return {to_snake(k): v for k, v in values.items()}

    # To Dictionary
    def to_dict(self) -> 'PackageResponseDict':
        """
        Alternative serialization path to return objects by camel case
        :return:
        """
        return jsonable_encoder(
            PackageResponse(
                **self.model_dump()
            ).model_dump(by_alias=True)
        )

    def model_dump(self, **kwargs):
        # Wrap model dump in jsonable_encoder
        # Handles the conversion of enums to strings
        return jsonable_encoder(
            super().model_dump(**kwargs)
        )

    def is_expired(self):
        # Float allowed so sub-day windows can be used for example for testing.
        expiry_days = float(environ.get('PACKAGE_EXPIRY_DAYS'))
        return (
            True if (self.request_time + timedelta(days=expiry_days)) < datetime.now(timezone.utc)
            else False
        )

    def is_deprecated(self):
        return (
            True if self.deprecated_time is not None
            else False
        )


class PackageQueryPaginatedResponse(QueryPaginatedResponse):
    """
    Job Query Response, includes a list of jobs, the total
    """
    url_placeholder: ClassVar[str] = get_packaging_endpoint_url()
    results: List[PackageResponseDict]

    @classmethod
    def resolve_url_placeholder(cls, **kwargs) -> str:

        # Get the url placeholder
        return cls.url_placeholder.format()
