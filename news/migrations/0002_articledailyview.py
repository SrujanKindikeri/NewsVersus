from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('news', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='ArticleDailyView',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(db_index=True)),
                ('view_count', models.PositiveIntegerField(default=0)),
                ('article', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='daily_views',
                    to='news.article',
                )),
            ],
            options={
                'verbose_name': 'Article Daily View',
                'verbose_name_plural': 'Article Daily Views',
                'ordering': ['-date', '-view_count'],
                'unique_together': {('article', 'date')},
            },
        ),
    ]
