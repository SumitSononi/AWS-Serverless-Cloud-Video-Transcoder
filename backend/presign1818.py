import os, json, boto3

s3 = boto3.client("s3")

BUCKET = os.environ.get("OUTPUT_BUCKET_NAME", "jcepot")
EXPIRES = int(os.environ.get("PRESIGN_EXPIRES", "3600"))

def lambda_handler(event, context):
    try:
        # --- Decode the body safely ---
        body = {}
        if event.get("body"):
            try:
                body = json.loads(event["body"])
            except:
                body = event["body"]
        else:
            body = event.get("queryStringParameters", {}) or {}

        key = body.get("key")

        if not key:
            return response(400, {"error": "Missing 'key' parameter", "received": body})

        # --- Generate presigned download URL ---
        url = s3.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": BUCKET,
                "Key": key
            },
            ExpiresIn=EXPIRES
        )

        return response(200, {"url": url})

    except Exception as e:
        return response(500, {"error": str(e), "event": event})


# --- CORS helper ---
def response(code, body):
    return {
        "statusCode": code,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST,GET"
        },
        "body": json.dumps(body)
    }
