import os

# On Vercel the filesystem is read-only except /tmp; the demo DB lives there.
os.environ.setdefault("DB_PATH", "/tmp/lead-scorer.sqlite3")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.management import call_command  # noqa: E402
from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
call_command("migrate", interactive=False, verbosity=0)
