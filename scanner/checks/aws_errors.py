def error_code(exc):
    """botocore ClientError carries .response["Error"]["Code"]. Avoids importing botocore."""
    return getattr(exc, "response", {}).get("Error", {}).get("Code")
