import django.db.models.deletion
import django.db.models.functions
import django.utils.timezone
import django_ckeditor_5.fields
import taggit.managers
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('taggit', '0006_rename_taggeditem_content_type_object_id_taggit_tagg_content_8fc721_idx'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # ── Category ────────────────────────────────────────────────
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id',          models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name',        models.CharField(max_length=100, unique=True)),
                ('slug',        models.SlugField(blank=True, max_length=120, unique=True)),
                ('description', models.TextField(blank=True)),
                ('icon',        models.CharField(
                    choices=[
                        ('bi-building-fill', 'Politics'),
                        ('bi-cpu-fill', 'Technology'),
                        ('bi-briefcase-fill', 'Business'),
                        ('bi-flask-fill', 'Science'),
                        ('bi-music-note-beamed', 'Culture'),
                        ('bi-trophy-fill', 'Sports'),
                        ('bi-globe', 'World'),
                        ('bi-heart-pulse-fill', 'Health'),
                        ('bi-camera-fill', 'Media'),
                        ('bi-mortarboard-fill', 'Education'),
                    ],
                    default='bi-globe', max_length=60,
                )),
                ('color',      models.CharField(default='#2563eb', max_length=7)),
                ('order',      models.PositiveSmallIntegerField(default=0)),
                ('is_active',  models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('parent',     models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='children', to='news.category',
                )),
            ],
            options={'verbose_name_plural': 'Categories', 'ordering': ['order', 'name']},
        ),

        # ── Article ─────────────────────────────────────────────────
        migrations.CreateModel(
            name='Article',
            fields=[
                ('id',      models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title',   models.CharField(max_length=250)),
                ('slug',    models.SlugField(blank=True, max_length=270, unique=True)),
                ('subtitle', models.CharField(blank=True, max_length=300)),
                ('excerpt',  models.TextField(max_length=500)),
                ('body',     django_ckeditor_5.fields.CKEditor5Field(verbose_name='Body')),
                ('featured_image',         models.ImageField(blank=True, null=True, upload_to='articles/featured/%Y/%m/')),
                ('featured_image_caption', models.CharField(blank=True, max_length=250)),
                ('featured_image_credit',  models.CharField(blank=True, max_length=150)),
                ('status',           models.CharField(
                    choices=[
                        ('draft', 'Draft'),
                        ('pending_review', 'Pending Review'),
                        ('approved', 'Approved'),
                        ('published', 'Published'),
                        ('rejected', 'Rejected'),
                        ('archived', 'Archived'),
                    ],
                    db_index=True, default='draft', max_length=20,
                )),
                ('rejection_reason', models.TextField(blank=True)),
                ('editor_note',      models.TextField(blank=True)),
                ('publish_date',     models.DateTimeField(blank=True, null=True)),
                ('created_at',       models.DateTimeField(auto_now_add=True)),
                ('updated_at',       models.DateTimeField(auto_now=True)),
                ('is_breaking',      models.BooleanField(default=False)),
                ('is_featured',      models.BooleanField(default=False)),
                ('allow_comments',   models.BooleanField(default=True)),
                ('views_count',      models.PositiveIntegerField(default=0, editable=False)),
                ('author', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='authored_articles',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('category', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='articles', to='news.category',
                )),
                ('reviewed_by', models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='reviewed_articles',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('tags', taggit.managers.TaggableManager(
                    blank=True,
                    help_text='A comma-separated list of tags.',
                    through='taggit.TaggedItem',
                    to='taggit.Tag',
                    verbose_name='Tags',
                )),
            ],
            options={'ordering': ['-publish_date', '-created_at']},
        ),

        migrations.AddIndex(
            model_name='article',
            index=models.Index(fields=['status', 'publish_date'], name='news_articl_status_pub_idx'),
        ),
        migrations.AddIndex(
            model_name='article',
            index=models.Index(fields=['category', 'status'], name='news_articl_cat_status_idx'),
        ),
        migrations.AddIndex(
            model_name='article',
            index=models.Index(fields=['author', 'status'], name='news_articl_author_status_idx'),
        ),

        # ── ArticleImage ─────────────────────────────────────────────
        migrations.CreateModel(
            name='ArticleImage',
            fields=[
                ('id',      models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('image',   models.ImageField(upload_to='articles/gallery/%Y/%m/')),
                ('caption', models.CharField(blank=True, max_length=250)),
                ('credit',  models.CharField(blank=True, max_length=150)),
                ('order',   models.PositiveSmallIntegerField(default=0)),
                ('article', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='gallery_images', to='news.article',
                )),
            ],
            options={'ordering': ['order', 'id']},
        ),

        # ── WorkflowEvent ────────────────────────────────────────────
        migrations.CreateModel(
            name='WorkflowEvent',
            fields=[
                ('id',          models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('from_status', models.CharField(blank=True, max_length=20)),
                ('to_status',   models.CharField(max_length=20)),
                ('note',        models.TextField(blank=True)),
                ('created_at',  models.DateTimeField(auto_now_add=True)),
                ('actor', models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='workflow_actions',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('article', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='workflow_events', to='news.article',
                )),
            ],
            options={'ordering': ['-created_at']},
        ),

        # ── Notification ─────────────────────────────────────────────
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id',         models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('kind',       models.CharField(
                    choices=[
                        ('submitted', 'Article Submitted'),
                        ('approved',  'Article Approved'),
                        ('rejected',  'Article Rejected'),
                        ('published', 'Article Published'),
                        ('edited',    'Article Edited by Editor'),
                    ],
                    max_length=20,
                )),
                ('message',    models.CharField(max_length=300)),
                ('is_read',    models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('article', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='notifications', to='news.article',
                )),
                ('recipient', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='notifications',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={'ordering': ['-created_at']},
        ),
    ]
