# Trident Time

A Seattle Mariners blog built with Django and SQLite.

## Run it on your computer

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
copy .env.example .env            # sets DJANGO_DEBUG=True for local use
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py createsuperuser
.\.venv\Scripts\python manage.py runserver
```

Open http://127.0.0.1:8000/ for the blog and http://127.0.0.1:8000/admin/ to write posts.

## Writing a post

1. Go to **/admin/**, then **Posts → Add post**.
2. Type a **title**. The web address (slug) fills itself in.
3. Optional: add a **subtitle**, a **category**, and a **featured image**. The featured image is the big
   picture on the home page. Wide photos look best. Big phone photos are shrunk and thumbnailed for you.
4. Write the **body** in the editor. To add pictures inside the post, click the picture button or just drag a photo into the editor.
5. Set **Status** to *Published* and click **Save**. To schedule a post, pick a future **publish date**.
   Drafts and scheduled posts are hidden from readers. Staff can still open them to preview.

The newest published post becomes the big headline on the home page. Older posts appear as cards below it.
Categories show up in the top menu as soon as they have a published post.

To change the tagline ("Mariners talk from the cheap seats"), edit `blog/context_processors.py`.

## Deploying to PythonAnywhere

These steps assume your PythonAnywhere username is `yourname`. Replace it everywhere below.

1. **Get the code there.** The easiest way is to push this folder to GitHub, then open a **Bash console** on PythonAnywhere and run:
   ```bash
   git clone https://github.com/<you>/trident_time.git
   cd trident_time
   mkvirtualenv --python=python3.13 trident
   pip install -r requirements.txt
   ```
2. **Create `~/trident_time/.env`** with:
   ```
   DJANGO_DEBUG=False
   DJANGO_SECRET_KEY=<output of: python -c "import secrets; print(secrets.token_urlsafe(50))">
   DJANGO_ALLOWED_HOSTS=yourname.pythonanywhere.com
   DJANGO_CSRF_TRUSTED_ORIGINS=https://yourname.pythonanywhere.com
   ```
3. **Set up the database and static files:**
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py collectstatic --noinput
   ```
4. **Web tab → Add a new web app → Manual configuration → Python 3.13.** Then set:
   - **Virtualenv:** `/home/yourname/.virtualenvs/trident`
   - **Source code:** `/home/yourname/trident_time`
   - **Static files:**

     | URL        | Directory                                |
     |------------|------------------------------------------|
     | `/static/` | `/home/yourname/trident_time/staticfiles` |
     | `/media/`  | `/home/yourname/trident_time/media`       |

   - **Force HTTPS:** on
5. **Edit the WSGI configuration file** (there's a link on the Web tab). Replace its contents with:
   ```python
   import os, sys
   path = "/home/yourname/trident_time"
   if path not in sys.path:
       sys.path.insert(0, path)
   os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
6. Click **Reload**. You're live.

**To update the site later:** run `git pull`, then `python manage.py migrate` and `python manage.py collectstatic --noinput`. Then click **Reload**.

**Backups:** all your content is in `db.sqlite3` plus the `media/` folder. Download both from the **Files** tab now and then.

## Project layout

```
config/          settings, URLs, WSGI
blog/            models (Post, Category), admin, views, RSS feed, tests
templates/       page templates (base layout, home, post, lists, 404)
static/css/      site.css (all styling, mobile-first)
static/img/      logo, avatar, favicons
```

Run the tests with `python manage.py test blog`.
