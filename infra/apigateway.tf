# --- API Gateway: the one public route ---------------------------------------
#
# HTTP API rather than REST: cheaper, simpler, and everything Slack needs
# (POST a JSON body, get a 200 back). One route: the Slack app's Event
# Subscriptions Request URL points here, and both subscribed events
# (app_mention, message.im) arrive on it. The receiver reads which event
# arrived from the payload.
#
# Authentication is NOT the gateway's job here. Slack cannot sign AWS SigV4
# requests, so the route is necessarily open; authenticity is established by
# the receiver's HMAC check against the Slack signing secret, which is the
# front-door control named in JAM-62. The gateway's contribution is blast
# radius: the only thing reachable from the internet is a starved Lambda.

resource "aws_apigatewayv2_api" "slack" {
  name          = "${var.name_prefix}-slack"
  protocol_type = "HTTP"
  description   = "Public entry point for Slack events (mentions + DMs); fronts the receiver Lambda."
}

resource "aws_apigatewayv2_integration" "receiver" {
  api_id                 = aws_apigatewayv2_api.slack.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.receiver.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "slack_events" {
  api_id    = aws_apigatewayv2_api.slack.id
  route_key = "POST /slack/events"
  target    = "integrations/${aws_apigatewayv2_integration.receiver.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.slack.id
  name        = "$default"
  auto_deploy = true
}

# Only this API, and only the events route, may invoke the receiver.
resource "aws_lambda_permission" "apigw_receiver" {
  statement_id  = "AllowSlackApiInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.receiver.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.slack.execution_arn}/*/*/slack/events"
}

# Paste this as the Event Subscriptions Request URL in the Slack app config.
# Slack immediately POSTs a url_verification challenge to it; the receiver
# echoes the challenge back, which is how the URL turns green in the console.
output "slack_request_url" {
  description = "Event Subscriptions Request URL for the Slack app."
  value       = "${aws_apigatewayv2_api.slack.api_endpoint}/slack/events"
}
