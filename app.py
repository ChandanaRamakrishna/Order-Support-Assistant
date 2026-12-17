import aws_cdk as cdk

from stack import OrderSupportStack

app = cdk.App()
OrderSupportStack(app, "OrderSupport")
app.synth()
