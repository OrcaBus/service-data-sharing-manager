#!/usr/bin/env python3

"""
SFN LAMBDA FUNCTION PLACEHOLDER: __list_files_with_portal_run_id_attribute_lambda_function_arn__

Given a portal run id, this script will return a list of all files associated with that run id.



"""

import typing
from typing import List, Dict, Any

from orcabus_api_tools.filemanager import (
    list_files_from_portal_run_id
)

if typing.TYPE_CHECKING:
    from data_sharing_tools.utils.models import WorkflowRunModelSlim

import re


def get_compiled_regex_list(regex_list: List[str]) -> List[typing.Pattern]:
    """
    Compile the regex strings of a workflow filter, each is searched for in the s3 key
    """
    return [
        re.compile(regex_iter_)
        for regex_iter_ in regex_list
    ]



def handler(event: Dict, context: Any) -> Dict[str, List[str]]:
    """
    Given a portal run id, this script will return a list of all files associated with that run id.
    :param event:
    :param context:
    :return:
    """

    # Get the portal run id from the event
    workflow_object: 'WorkflowRunModelSlim' = event['workflowRunObject']

    # Get the portal run id from the workflow object
    portal_run_id = workflow_object['portalRunId']

    # Filters are keyed by the exact workflow name, workflows without an entry are not filtered
    workflow_filters: Dict[str, List[Dict[str, str]]] = event.get('workflowFilters') or {}

    file_obj_list = list_files_from_portal_run_id(
        portal_run_id=portal_run_id,
    )

    # Filter files by workflow name
    if workflow_object['workflowName'] in workflow_filters:
        regex_list = get_compiled_regex_list([
            file_filter_iter_['regex']
            for file_filter_iter_ in workflow_filters[workflow_object['workflowName']]
        ])
        file_object_list_filtered = [
            file_object_iter_
            for file_object_iter_ in file_obj_list
            if any(regex_iter_.search(file_object_iter_['key']) for regex_iter_ in regex_list)
        ]
    else:
        file_object_list_filtered = file_obj_list

    return {
        "ingestIdList": sorted(set(list(map(
            lambda file_object_iter_: file_object_iter_['ingestId'],
            file_object_list_filtered
        ))))
    }
