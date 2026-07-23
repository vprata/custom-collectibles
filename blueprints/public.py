"""
Public blueprint: read-only gallery and search for Public Viewers.
Implements FR-06 and FR-07.
"""

from flask import Blueprint, render_template, request, current_app
from bson.objectid import ObjectId
from bson.regex import Regex

public_bp = Blueprint('public', __name__)


@public_bp.route('/')
def index():
    """Landing page + list of public collections."""
    db = current_app.db
    public_collections = list(
        db.collections.find({'is_public': True}).sort('name', 1).limit(50)
    )
    # Enrich with owner username and item count
    for col in public_collections:
        owner = db.users.find_one({'_id': col['user_id']})
        col['owner_name'] = owner['username'] if owner else 'Unknown'
        col['item_count'] = db.items.count_documents({'collection_id': col['_id']})

    return render_template('public/index.html', collections=public_collections)


@public_bp.route('/gallery/<collection_id>')
def gallery(collection_id):
    """Public read-only view of a single collection."""
    db = current_app.db
    collection = db.collections.find_one({
        '_id': ObjectId(collection_id),
        'is_public': True
    })
    if not collection:
        return render_template('public/not_found.html'), 404

    owner = db.users.find_one({'_id': collection['user_id']})
    collection['owner_name'] = owner['username'] if owner else 'Unknown'

    items = list(db.items.find({'collection_id': ObjectId(collection_id)}).sort('name', 1))
    return render_template('public/gallery.html', collection=collection, items=items)


@public_bp.route('/search')
def search():
    """Simple search across public collections and their items."""
    q = request.args.get('q', '').strip()
    results = {'collections': [], 'items': []}

    if q:
        db = current_app.db
        regex = Regex(q, 'i')

        # Search public collections by name
        results['collections'] = list(
            db.collections.find({'is_public': True, 'name': regex}).limit(20)
        )

        # Search items that belong to public collections
        public_ids = [c['_id'] for c in db.collections.find({'is_public': True}, {'_id': 1})]
        results['items'] = list(
            db.items.find({
                'collection_id': {'$in': public_ids},
                '$or': [
                    {'name': regex},
                    {'custom_fields.value': regex}
                ]
            }).limit(30)
        )

    return render_template('public/search.html', query=q, results=results)
