from fastapi import status

AUTH_RESPONSES = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Unauthorized"},
}
VALIDATION_RESPONSES = {
    status.HTTP_422_UNPROCESSABLE_ENTITY: {"description": "Validation error"},
}
FORBIDDEN_RESPONSE = {
    status.HTTP_403_FORBIDDEN: {"description": "Forbidden"},
}
NOT_FOUND_RESPONSE = {
    status.HTTP_404_NOT_FOUND: {"description": "Resource not found"},
}
ACCESS_RESPONSES = {
    **AUTH_RESPONSES,
    **FORBIDDEN_RESPONSE,
    **NOT_FOUND_RESPONSE,
}
WRITE_RESPONSES = {
    **ACCESS_RESPONSES,
    status.HTTP_409_CONFLICT: {"description": "Conflict or archived project"},
    **VALIDATION_RESPONSES,
}
