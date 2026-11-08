import os

# Must be set before the app is imported; the health test never connects to this database.
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
