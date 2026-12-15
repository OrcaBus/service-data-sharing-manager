#!/usr/bin/env python3
"""
SFN LAMBDA FUNCTION PLACEHOLDER: __check_workflow_run_libraries_in_package_lambda_function_arn__
Check that all the libraries linked to each workflow run in a package are included in the package.
This stops a package from sharing results for a library that was not selected for sharing,
e.g. the matched normal of a tumor sample.

Reads the libraries and workflow runs the step function has already stored in DynamoDB,
and raises RunLibrariesNotInPackageError listing each run and its missing libraries.
"""
# Standard imports
import logging
from typing import Dict, List

# Layer imports
from data_sharing_tools.utils.dynamodb_helpers import query_dynamodb_table
from data_sharing_tools.utils.models import WorkflowRunModelSlim

# Set logging
logger = logging.getLogger()
logger.setLevel("INFO")


class RunLibrariesNotInPackageError(ValueError):
    """
    The step function catches this error name and marks the package as FAILED
    """
    pass


def get_missing_library_ids(workflow_run: WorkflowRunModelSlim, package_library_ids: List[str]) -> List[str]:
    missing_library_ids = set()
    for library in workflow_run.get("libraries", []):
        if library["libraryId"] not in package_library_ids:
            missing_library_ids.add(library["libraryId"])
    return sorted(missing_library_ids)


def get_error_message(missing_library_ids_by_run: Dict[str, List[str]], workflow_names_by_run: Dict[str, str]) -> str:
    lines = [
        "Workflow runs are linked to libraries that are not in the package libraries. "
        "Add these libraries to the package request or remove the runs."
    ]
    for portal_run_id in sorted(missing_library_ids_by_run):
        workflow_name = workflow_names_by_run.get(portal_run_id)
        workflow_str = f" (workflow: {workflow_name})" if workflow_name else ""
        missing_library_ids_str = ", ".join(missing_library_ids_by_run[portal_run_id])
        lines.append(f"- portalRunId {portal_run_id}{workflow_str}: missing libraries {missing_library_ids_str}")
    return "\n".join(lines)


def handler(event, context):
    """
    Given a packaging job id, check the workflow run libraries against the package libraries
    :param event:
    :param context:
    :return:
    """
    packaging_job_id = event["packagingJobId"]

    libraries = query_dynamodb_table(packaging_job_id, "library")
    workflow_runs: List[WorkflowRunModelSlim] = query_dynamodb_table(packaging_job_id, "workflow")

    package_library_ids = []
    for library in libraries:
        package_library_ids.append(library["libraryId"])

    logger.info(f"Checking {len(workflow_runs)} workflow runs against {len(package_library_ids)} package libraries")

    missing_library_ids_by_run = {}
    workflow_names_by_run = {}
    for workflow_run in workflow_runs:
        missing_library_ids = get_missing_library_ids(workflow_run, package_library_ids)
        if missing_library_ids:
            missing_library_ids_by_run[workflow_run["portalRunId"]] = missing_library_ids
            workflow_names_by_run[workflow_run["portalRunId"]] = workflow_run.get("workflowName")

    if missing_library_ids_by_run:
        raise RunLibrariesNotInPackageError(get_error_message(missing_library_ids_by_run, workflow_names_by_run))

    return {}
