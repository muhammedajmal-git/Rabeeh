"""Django ORM model for Product Categories."""
from django.db import models
from django.db.models.functions import Lower


class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'stockora_categories'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(Lower('name'), name='uniq_category_name_ci'),
        ]

    def __str__(self):
        return self.name
