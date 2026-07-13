# Settings package initialization
# Selects the appropriate settings module based on DJANGO_ENV environment variable.
# Defaults to 'dev' if not set, so local development works out of the box.
import os

environment = os.environ.get('DJANGO_ENV', 'dev')

if environment == 'prod':
    from .prod import *  # noqa: F401, F403
else:
    from .dev import *  # noqa: F401, F403
