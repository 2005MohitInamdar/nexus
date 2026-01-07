import secrets

# Generate JWT secret key
jwt_secret = secrets.token_urlsafe(64)
print(f"JWT_SECRET_KEY={jwt_secret}")

# Generate Flask secret key too
flask_secret = secrets.token_urlsafe(32)
print(f"SECRET_KEY={flask_secret}")
