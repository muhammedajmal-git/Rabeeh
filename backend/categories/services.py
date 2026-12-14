"""Business logic for Category Master using Django ORM."""
from django.db.models import Count, Q
from categories.models import Category
from config.exceptions import ConflictError, NotFoundError, ValidationError
from config.utils import parse_pk
from products.models import Product
from settings_app.bootstrap import ensure_defaults_seeded


def _serialize_category(cat, product_count=None):
    return {
        'id': str(cat.id),
        'name': cat.name,
        'description': cat.description,
        'is_active': bool(cat.is_active),
        'product_count': product_count if product_count is not None else getattr(cat, 'product_count', 0),
        'created_at': cat.created_at.isoformat() if cat.created_at else None,
        'updated_at': cat.updated_at.isoformat() if cat.updated_at else None,
    }


def list_categories(search='', active_only=False):
    ensure_defaults_seeded()
    qs = Category.objects.all()
    if search:
        s = search.strip()
        qs = qs.filter(Q(name__icontains=s) | Q(description__icontains=s))
    if active_only:
        qs = qs.filter(is_active=True)

    qs = qs.annotate(
        product_count=Count('products', filter=Q(products__is_archived=False))
    ).order_by('name')
    return [_serialize_category(cat) for cat in qs]


def get_category(category_id):
    pk = parse_pk(category_id, 'category id')
    cat = Category.objects.annotate(
        product_count=Count('products', filter=Q(products__is_archived=False))
    ).filter(id=pk).first()
    if not cat:
        raise NotFoundError('Category not found.')
    return _serialize_category(cat)


def create_category(data):
    name = (data.get('name') or '').strip()
    if not name:
        raise ValidationError('Category name is required.')
    if Category.objects.filter(name__iexact=name).exists():
        raise ConflictError(f'Category "{name}" already exists.')

    cat = Category.objects.create(
        name=name,
        description=(data.get('description') or '').strip(),
        is_active=bool(data.get('is_active', True)),
    )
    return _serialize_category(cat, product_count=0)


def update_category(category_id, data):
    pk = parse_pk(category_id, 'category id')
    cat = Category.objects.filter(id=pk).first()
    if not cat:
        raise NotFoundError('Category not found.')

    if 'name' in data:
        name = (data.get('name') or '').strip()
        if not name:
            raise ValidationError('Category name cannot be empty.')
        if Category.objects.filter(name__iexact=name).exclude(id=cat.id).exists():
            raise ConflictError(f'Category "{name}" already exists.')
        cat.name = name

    if 'description' in data:
        cat.description = (data.get('description') or '').strip()

    if 'is_active' in data:
        cat.is_active = bool(data['is_active'])

    cat.save()
    return get_category(cat.id)


def delete_category(category_id):
    pk = parse_pk(category_id, 'category id')
    cat = Category.objects.filter(id=pk).first()
    if not cat:
        raise NotFoundError('Category not found.')

    in_use_count = Product.objects.filter(category=cat).count()
    if in_use_count > 0:
        raise ConflictError(
            f'Cannot delete category "{cat.name}" because it is assigned to '
            f'{in_use_count} product(s). Reassign or deactivate the category instead.'
        )

    cat.delete()
    return {'deleted': True, 'id': str(pk)}
