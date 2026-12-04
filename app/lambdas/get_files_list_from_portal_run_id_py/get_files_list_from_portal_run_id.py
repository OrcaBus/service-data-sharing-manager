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


def get_regex_list_from_extensions(extensions: List[str]) -> List[typing.Pattern]:
    """
    Convert file extensions (without the leading dot, e.g. 'vcf.gz')
    into compiled regexes that match the end of an s3 key.
    """
    return [
        re.compile(rf"\.{re.escape(extension_iter_.lstrip('.'))}$", re.IGNORECASE)
        for extension_iter_ in extensions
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
    workflow_filters: Dict[str, Dict[str, List[str]]] = event.get('workflowFilters') or {}

    file_obj_list = list_files_from_portal_run_id(
        portal_run_id=portal_run_id,
    )

    # Filter files by workflow name
    if workflow_object['workflowName'] in workflow_filters:
        regex_list = get_regex_list_from_extensions(
            workflow_filters[workflow_object['workflowName']]['extensions']
        )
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


# if __name__ == "__main__":
#     from os import environ
#     import json
#
#     environ['AWS_PROFILE'] = 'umccr-development'
#     environ['AWS_REGION'] = 'ap-southeast-2'
#     environ['HOSTNAME_SSM_PARAMETER'] = '/hosted_zone/umccr/name'
#     environ['ORCABUS_TOKEN_SECRET_ID'] = 'orcabus/token-service-jwt'
#     print(
#         json.dumps(
#             handler(
#                 {
#                     "workflowRunObject": {
#                         "orcabusId": "wfr.01JCPJQ3YA7Y539QEN95ZRD8DE",
#                         "currentState": {
#                             "orcabusId": "stt.01JCQ49EBDG742K6TSPHXVYF8N",
#                             "status": "SUCCEEDED",
#                             "timestamp": "2024-11-15T05:21:10.289000Z"
#                         },
#                         "libraries": [
#                             {
#                                 "orcabusId": "lib.01JBB5Y411MZ9J2JSGX332MD3T",
#                                 "libraryId": "L2401547"
#                             },
#                             {
#                                 "orcabusId": "lib.01JBB5Y3YMTRWYNT4F6DAS3YP7",
#                                 "libraryId": "L2401546"
#                             }
#                         ],
#                         "workflow": {
#                             "orcabusId": "wfl.01JBGCW3Z9ERKSX5E61JQYSYAJ",
#                             "workflowName": "tumor-normal",
#                             "workflowVersion": "4.2.4",
#                             "executionEngine": "Unknown",
#                             "executionEnginePipelineId": "Unknown"
#                         },
#                         "analysisRun": None,
#                         "portalRunId": "2024111463c05a04",
#                         "executionId": None,
#                         "workflowRunName": "umccr--automated--tumor-normal--4-2-4--2024111463c05a04",
#                         "comment": None,
#                     }
#                 },
#                 None
#             ),
#             indent=4
#         )
#     )
#
#     # {
#     #     "ingestIdList": [
#     #         "01932e37-01a1-7d12-9a69-006d44292b5b",
#     #         "01932e37-0290-76e0-8d03-b624c925c4ae",
#     #         ....
#     #         "01932e41-26a2-7b31-9487-c6e679d80cd1"
#     #     ]
#     # }
#

# if __name__ == "__main__":
#     from os import environ
#     import json
#
#     environ['AWS_PROFILE'] = 'umccr-production'
#     environ['AWS_REGION'] = 'ap-southeast-2'
#     environ['HOSTNAME_SSM_PARAMETER_NAME'] = '/hosted_zone/umccr/name'
#     environ['ORCABUS_TOKEN_SECRET_ID'] = 'orcabus/token-service-jwt'
#     print(
#         json.dumps(
#             handler(
#                 {
#                     "workflowRunObject": {
#                         "orcabusId": "wv1.01HKGKG70074SSADGKHRFRAA9M",
#                         "timestamp": "2024-01-07T00:00:00Z",
#                         "workflowName": "umccrise",
#                         "workflowVersion": "2.3.1--1--9344851",
#                         "portalRunId": "202401075d94d609",
#                         "libraries": [
#                             {
#                                 "libraryId": "L2301517",
#                                 "orcabusId": "lib.01JBMVJ2EPCW8W051H82JF4MTX"
#                             },
#                             {
#                                 "libraryId": "L2301512",
#                                 "orcabusId": "lib.01JBMVJ1DQHB5HA6MP7BDYE94K"
#                             }
#                         ]
#                     }
#                 },
#                 None
#             ),
#             indent=4
#         )
#     )
#
#     # {
#     #     "ingestIdList": [
#     #         "01932e37-01a1-7d12-9a69-006d44292b5b",
#     #         "01932e37-0290-76e0-8d03-b624c925c4ae",
#     #         ....
#     #         "01932e41-26a2-7b31-9487-c6e679d80cd1"
#     #     ]
#     # }
# #


# if __name__ == "__main__":
#     from os import environ
#     import json
#
#     environ['AWS_PROFILE'] = 'umccr-production'
#     environ['AWS_REGION'] = 'ap-southeast-2'
#     environ['HOSTNAME_SSM_PARAMETER'] = '/hosted_zone/umccr/name'
#     environ['ORCABUS_TOKEN_SECRET_ID'] = 'orcabus/token-service-jwt'
#     print(
#         json.dumps(
#             handler(
#                 {
#                     "workflowRunObject": {
#                         "orcabusId": "wfr.01JD20PQGM58RYT7WMK9KQK0XE",
#                         "timestamp": "2024-09-15T11:02:38.140000Z",
#                         "portalRunId": "202409157b57b94a",  # pragma: allowlist secret
#                         "workflowName": "umccrise",
#                         "workflowVersion": "2.3.1",
#                         "libraries": [
#                             {
#                                 "orcabusId": "lib.01JBMVZRC90TM1R4WF6WM75KD4",
#                                 "libraryId": "L2401365"
#                             },
#                             {
#                                 "orcabusId": "lib.01JBMVZRB85AY759W9CX9JRJMD",
#                                 "libraryId": "L2401364"
#                             }
#                         ]
#                     }
#                 },
#                 None
#             ),
#             indent=4
#         )
#     )
#
#     # {
#     #     "ingestIdList": [
#     #         "01932e37-01a1-7d12-9a69-006d44292b5b",
#     #         "01932e37-0290-76e0-8d03-b624c925c4ae",
#     #         ....
#     #         "01932e41-26a2-7b31-9487-c6e679d80cd1"
#     #     ]
#     # }
# #


# if __name__ == "__main__":
#     from os import environ
#     import json
#
#     environ['AWS_PROFILE'] = 'umccr-production'
#     environ['AWS_REGION'] = 'ap-southeast-2'
#     environ['HOSTNAME_SSM_PARAMETER_NAME'] = '/hosted_zone/umccr/name'
#     environ['ORCABUS_TOKEN_SECRET_ID'] = 'orcabus/token-service-jwt'
#     print(
#         json.dumps(
#             handler(
#                 {
#                     "workflowRunObject": {
#                         "orcabusId": "wv1.01HZB3XW00SD59RB456ZFBM1M6",
#                         "timestamp": "2024-06-02T00:00:00Z",
#                         "workflowName": "umccrise",
#                         "workflowVersion": "2.3.1--1--9344851",
#                         "portalRunId": "20240602e4238704",
#                         "libraries": [
#                             {
#                                 "libraryId": "L2400668",
#                                 "orcabusId": "lib.01JBMVY7RK8ZDRZEKMPV8K60Z3"
#                             },
#                             {
#                                 "libraryId": "L2400667",
#                                 "orcabusId": "lib.01JBMVY7QFA11HR5J4JS3Y2Y6K"
#                             }
#                         ]
#                     }
#                 },
#                 None
#             ),
#             indent=4
#         )
#     )
#
#     # {
#     #     "ingestIdList": [
#     #         "01932e37-01a1-7d12-9a69-006d44292b5b",
#     #         "01932e37-0290-76e0-8d03-b624c925c4ae",
#     #         ....
#     #         "01932e41-26a2-7b31-9487-c6e679d80cd1"
#     #     ]
#     # }
# #
