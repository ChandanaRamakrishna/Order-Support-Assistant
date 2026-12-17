from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as ddb
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_s3_deployment as s3deploy
from constructs import Construct


class OrderSupportStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        model_id = self.node.try_get_context("model_id") or "amazon.nova-lite-v1:0"

        table = ddb.Table(
            self, "Orders",
            partition_key=ddb.Attribute(name="customer_id", type=ddb.AttributeType.STRING),
            sort_key=ddb.Attribute(name="order_id", type=ddb.AttributeType.STRING),
            billing_mode=ddb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,  # demo only
        )
        bucket = s3.Bucket(
            self, "Policies",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )
        s3deploy.BucketDeployment(
            self, "PolicyUpload",
            sources=[s3deploy.Source.asset("data")], destination_bucket=bucket,
        )
        fn = lambda_.Function(
            self, "Assistant",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="handler.lambda_handler",
            code=lambda_.Code.from_asset("src", exclude=["__pycache__"]),
            timeout=Duration.seconds(8),
            memory_size=512,
            environment={"TABLE_NAME": table.table_name,
                         "BUCKET_NAME": bucket.bucket_name,
                         "MODEL_ID": model_id},
        )
        # Least privilege: one read action per resource.
        table.grant(fn, "dynamodb:GetItem")
        fn.add_to_role_policy(iam.PolicyStatement(
            actions=["s3:GetObject"], resources=[bucket.arn_for_objects("policy.md")]))
        fn.add_to_role_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel"],
            resources=[f"arn:{self.partition}:bedrock:{self.region}::foundation-model/{model_id}"]))

        CfnOutput(self, "TableName", value=table.table_name)
        CfnOutput(self, "FunctionName", value=fn.function_name)
