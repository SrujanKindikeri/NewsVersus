# Verse News

Independent journalism platform — Django 5, PostgreSQL, Bootstrap 5.

## Tech Stack

| Layer        | Technology                          |
|-------------|--------------------------------------|
| Backend      | Django 5.0, Python 3.12             |
| Database     | PostgreSQL 16                        |
| Rich Text    | django-ckeditor-5                   |
| Tags         | django-taggit                        |
| Frontend     | Bootstrap 5.3, Bootstrap Icons       |
| Container    | Docker + Docker Compose + Nginx      |

---

## Role System

| Role           | Create | Edit Own | Submit | Review | Approve/Reject | Publish | Delete Any |
|----------------|--------|----------|--------|--------|----------------|---------|------------|
| Admin          | ✓      | ✓        | ✓      | ✓      | ✓              | ✓       | ✓          |
| Editor         | ✓      | ✓        | ✓      | ✓      | ✓              | ✓       | –          |
| Staff Reporter | ✓      | ✓ (own)  | ✓      | –      | –              | –       | – (own draft)|
| Viewer         | –      | –        | –      | –      | –              | –       | –          |

---

## Workflow

```
Draft ──[reporter submits]──► Pending Review
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
                Approved        Rejected         Published
                    │               │
        [editor publishes]   [reporter revises]
                    │               │
                Published        Draft
```

All transitions are recorded in `WorkflowEvent` (audit log).
Authors receive `Notification` records at each state change.

---

## Project Structure

```
NewsVersus/
├── versenews/              Django project (settings, urls, wsgi)
├── accounts/               Custom user model + auth + roles
│   └── migrations/
├── core/                   Public pages (home, about, contact)
│   └── migrations/
├── news/                   Article system + newsroom
│   ├── models.py           Category, Article, ArticleImage,
│   │                         WorkflowEvent, Notification
│   ├── views.py            Public + dashboard + workflow views
│   ├── workflow.py         State-transition service layer
│   ├── forms.py            ArticleForm, formsets, search
│   ├── urls.py             Public + newsroom URL patterns
│   ├── admin.py            Rich admin with inline history
│   ├── templatetags/
│   │   └── news_tags.py    Filters + simple tags
│   ├── management/
│   │   └── commands/
│   │       └── seed_data.py
│   └── migrations/
├── templates/
│   ├── base.html
│   ├── partials/           navbar.html, footer.html
│   ├── core/               home, about, contact
│   ├── accounts/           login, register, profile, password-reset
│   └── news/
│       ├── article_list.html
│       ├── article_detail.html
│       ├── category_detail.html
│       ├── tag_detail.html
│       ├── partials/       article_card, sidebar
│       └── dashboard/
│           ├── base_dashboard.html  (dark sidebar layout)
│           ├── index.html           (stats + article table)
│           ├── article_form.html    (create/edit + gallery)
│           ├── article_review.html  (editor decision panel)
│           ├── review_queue.html    (pending articles)
│           ├── notifications.html
│           ├── article_confirm_delete.html
│           └── article_confirm_submit.html
├── static/
│   ├── css/main.css
│   ├── css/dashboard.css
│   ├── css/article_content.css
│   ├── css/article_form.css
│   └── js/main.js
├── nginx/nginx.conf
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Quick Start — Docker

```bash
# 1. Clone
git clone <repo-url> && cd NewsVersus

# 2. Configure environment
cp .env.example .env
# Edit .env — set DB_PASSWORD and SECRET_KEY

# 3. Build and start
docker compose up --build -d

# 4. Run migrations and seed
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_data

# 5. Open http://localhost
```

---

## Quick Start — Local Development

```bash
# 1. Create venv
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure .env  (set DB_HOST=localhost)

# 4. Migrate and seed
python manage.py migrate
python manage.py seed_data

# 5. Run
python manage.py runserver
```

---

## Demo Accounts (created by seed_data)

| Role           | Username        | Password       |
|----------------|-----------------|----------------|
| Admin          | admin_user      | Admin@1234     |
| Editor         | editor_user     | Editor@1234    |
| Staff Reporter | reporter_user   | Reporter@1234  |
| Viewer         | viewer_user     | Viewer@1234    |

---

## URL Reference

### Public
| URL                             | Description               |
|---------------------------------|---------------------------|
| `/`                             | Homepage                  |
| `/about/`                       | About page                |
| `/contact/`                     | Contact form              |
| `/news/`                        | Article listing           |
| `/news/<slug>/`                 | Article detail            |
| `/news/category/<slug>/`        | Category page             |
| `/news/tag/<slug>/`             | Tag page                  |

### Newsroom (login required)
| URL                                      | Description              |
|------------------------------------------|--------------------------|
| `/news/newsroom/`                        | Dashboard (all articles) |
| `/news/newsroom/create/`                 | New article editor       |
| `/news/newsroom/<slug>/edit/`            | Edit article             |
| `/news/newsroom/<slug>/submit/`          | Submit for review        |
| `/news/newsroom/<slug>/delete/`          | Delete article           |
| `/news/newsroom/my/drafts/`              | My drafts                |
| `/news/newsroom/my/pending/`             | My pending articles      |
| `/news/newsroom/my/published/`           | My published articles    |
| `/news/newsroom/my/rejected/`            | My rejected articles     |
| `/news/newsroom/review/`                 | Review queue (editor+)   |
| `/news/newsroom/review/<slug>/`          | Review single article    |
| `/news/newsroom/notifications/`          | Notifications            |

### Accounts
| URL                               | Description         |
|-----------------------------------|---------------------|
| `/accounts/login/`                | Sign in             |
| `/accounts/register/`             | Create account      |
| `/accounts/profile/`              | View profile        |
| `/accounts/profile/edit/`         | Edit profile        |
| `/accounts/password-reset/`       | Password reset      |
| `/admin/`                         | Django admin        |
# NewsVersus
