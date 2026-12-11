import { PythonFunction } from '@aws-cdk/aws-lambda-python-alpha';
import { ILayerVersion } from 'aws-cdk-lib/aws-lambda';
import { ITableV2 } from 'aws-cdk-lib/aws-dynamodb';
import { IBucket } from 'aws-cdk-lib/aws-s3';

export type LambdaName =
  | 'checkWorkflowRunLibrariesInPackage'
  | 'createCsvForS3StepsCopy'
  | 'createScriptFromPresignedUrlsList'
  | 'generatePresignedUrlsForDataObjects'
  | 'getFastqObjectFromFastqId'
  | 'getFileAndRelativePathFromS3AttributeId'
  | 'getFilesAndRelativePathsFromS3AttributeIds'
  | 'getLibraryObjectFromLibraryOrcabusId'
  | 'getS3DestinationAndSourceUriMappings'
  | 'getWorkflowFromPortalRunId'
  | 'handleWorkflowInputs'
  | 'getFastqsFromLibraryIdAndInstrumentRunIdList'
  | 'getFastqsInPackagingJob'
  | 'getPrimaryDataPathPrefixFromPackagingJob'
  | 'getFilesListFromPortalRunId'
  | 'listPortalRunIdsInLibrary'
  | 'packageFileToJsonlData'
  | 'checkStepsCopyOutput'
  | 'queryAndCollectIcav2Prefixes'
  | 'syncFilemanager'
  | 'updatePackagingJobApi'
  | 'updatePushJobApi'
  | 'updateIngestId'
  | 'uploadArchiveFileListAsCsv'
  | 'uploadPushJobToS3'
  | 'getDynamodbEvaluatedKeyList'
  | 'findMatchingJobsForRun'
  | 'notifySlack'
  | 'extractSlackActionContext'
  | 'verifySlackRequest'
  | 'deprecatePackage'
  | 'taskTokenTriggerJobAndTrack'
  | 'taskTokenResolve'
  | 'taskTokenHeartbeat';

export const lambdaNameList: LambdaName[] = [
  'checkWorkflowRunLibrariesInPackage',
  'createCsvForS3StepsCopy',
  'createScriptFromPresignedUrlsList',
  'generatePresignedUrlsForDataObjects',
  'getFastqObjectFromFastqId',
  'getFileAndRelativePathFromS3AttributeId',
  'getFilesAndRelativePathsFromS3AttributeIds',
  'getLibraryObjectFromLibraryOrcabusId',
  'getS3DestinationAndSourceUriMappings',
  'getWorkflowFromPortalRunId',
  'handleWorkflowInputs',
  'getFastqsFromLibraryIdAndInstrumentRunIdList',
  'getFastqsInPackagingJob',
  'getPrimaryDataPathPrefixFromPackagingJob',
  'getFilesListFromPortalRunId',
  'listPortalRunIdsInLibrary',
  'packageFileToJsonlData',
  'checkStepsCopyOutput',
  'queryAndCollectIcav2Prefixes',
  'syncFilemanager',
  'updatePackagingJobApi',
  'updatePushJobApi',
  'updateIngestId',
  'uploadArchiveFileListAsCsv',
  'uploadPushJobToS3',
  'getDynamodbEvaluatedKeyList',
  'findMatchingJobsForRun',
  'notifySlack',
  'extractSlackActionContext',
  'verifySlackRequest',
  'deprecatePackage',
  'taskTokenTriggerJobAndTrack',
  'taskTokenResolve',
  'taskTokenHeartbeat',
];

export interface Requirements {
  needsOrcabusApiToolsLayer?: boolean;
  needsDataSharingToolsLayer?: boolean;
  needsMartLayer?: boolean;
  needsDbPermissions?: boolean;
  needsPackagingApiTableReadPermissions?: boolean;
  needsStepsS3UploadPermissions?: boolean;
  needsStepsS3DownloadPermissions?: boolean;
  needsPackagingBucketPermissions?: boolean;
  needsHigherMemory?: boolean;
  needsTaskTokenTablePermissions?: boolean;
  needsTaskTokenSendPermissions?: boolean;
}

export const lambdaRequirementsMap: { [key in LambdaName]: Requirements } = {
  checkWorkflowRunLibrariesInPackage: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsDbPermissions: true,
  },
  createCsvForS3StepsCopy: {
    needsStepsS3UploadPermissions: true,
  },
  createScriptFromPresignedUrlsList: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsDbPermissions: true,
    needsPackagingBucketPermissions: true,
  },
  generatePresignedUrlsForDataObjects: {
    needsOrcabusApiToolsLayer: true,
  },
  getFastqObjectFromFastqId: {
    needsOrcabusApiToolsLayer: true,
  },
  getFileAndRelativePathFromS3AttributeId: {
    needsOrcabusApiToolsLayer: true,
    needsDataSharingToolsLayer: true,
  },
  getFilesAndRelativePathsFromS3AttributeIds: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
  },
  getLibraryObjectFromLibraryOrcabusId: {
    needsOrcabusApiToolsLayer: true,
  },
  getS3DestinationAndSourceUriMappings: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsDbPermissions: true,
    needsHigherMemory: true,
  },
  getWorkflowFromPortalRunId: {
    needsOrcabusApiToolsLayer: true,
    needsMartLayer: true,
    needsHigherMemory: true,
  },
  handleWorkflowInputs: {
    needsOrcabusApiToolsLayer: true,
  },
  getFastqsFromLibraryIdAndInstrumentRunIdList: {
    needsOrcabusApiToolsLayer: true,
  },
  getFilesListFromPortalRunId: {
    needsOrcabusApiToolsLayer: true,
  },
  syncFilemanager: {
    needsOrcabusApiToolsLayer: true,
  },
  queryAndCollectIcav2Prefixes: {
    needsOrcabusApiToolsLayer: true,
    needsDataSharingToolsLayer: true,
    needsDbPermissions: true,
    needsHigherMemory: true,
  },
  listPortalRunIdsInLibrary: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsMartLayer: true,
    needsHigherMemory: true,
  },
  packageFileToJsonlData: {
    needsDbPermissions: true,
    needsStepsS3UploadPermissions: true,
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsHigherMemory: true,
  },
  checkStepsCopyOutput: {
    needsStepsS3DownloadPermissions: true,
    needsHigherMemory: true,
  },
  updatePackagingJobApi: {
    needsOrcabusApiToolsLayer: true,
  },
  updatePushJobApi: {
    needsOrcabusApiToolsLayer: true,
  },
  uploadArchiveFileListAsCsv: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsHigherMemory: true,
  },
  uploadPushJobToS3: {
    needsDbPermissions: true,
    needsDataSharingToolsLayer: true,
    needsPackagingBucketPermissions: true,
    needsOrcabusApiToolsLayer: true,
    needsHigherMemory: true,
  },
  getDynamodbEvaluatedKeyList: {
    needsDbPermissions: true,
  },

  findMatchingJobsForRun: {
    needsOrcabusApiToolsLayer: true,
    needsMartLayer: true,
    needsPackagingBucketPermissions: true,
  },
  notifySlack: {
    needsOrcabusApiToolsLayer: true,
    needsStepsS3DownloadPermissions: true,
  },
  updateIngestId: {
    needsOrcabusApiToolsLayer: true,
  },
  getFastqsInPackagingJob: {
    needsDataSharingToolsLayer: true,
    needsOrcabusApiToolsLayer: true,
    needsDbPermissions: true,
    needsHigherMemory: true,
  },
  getPrimaryDataPathPrefixFromPackagingJob: {
    needsPackagingApiTableReadPermissions: true,
  },
  extractSlackActionContext: {},
  verifySlackRequest: {},
  deprecatePackage: {
    needsOrcabusApiToolsLayer: true,
  },
  taskTokenTriggerJobAndTrack: {
    needsOrcabusApiToolsLayer: true,
    needsTaskTokenTablePermissions: true,
  },
  taskTokenResolve: {
    needsTaskTokenTablePermissions: true,
    needsTaskTokenSendPermissions: true,
  },
  taskTokenHeartbeat: {
    needsOrcabusApiToolsLayer: true,
    needsTaskTokenTablePermissions: true,
    needsTaskTokenSendPermissions: true,
  },
};

export interface LambdaProps {
  // Lambda name
  lambdaName: LambdaName;
  // Layer versions
  dataSharingToolsLayer: ILayerVersion;
  // Database permissions
  packagingLookUpTable: ITableV2;
  packagingApiTable: ITableV2;
  packagingLookUpBucket: IBucket;
  taskTokenTable: ITableV2;
  // S3 Steps Copy Permissions
  s3StepsCopyBucket: IBucket;
  s3StepsCopyBucketPrefix: string;
  // Athena
  athenaQueryResultsBucket: IBucket;
}

export type BuildAllLambdaProps = Omit<LambdaProps, 'lambdaName'>;

export interface LambdaObject {
  // Lambda name
  lambdaName: LambdaName;
  lambdaFunction: PythonFunction;
}
