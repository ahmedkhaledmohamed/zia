#!/usr/bin/env python3
"""
Update RAG recipe documents to include ingredient metadata.
This script connects to the production database and adds ingredients to recipes.
"""
import os
import psycopg

# Recipe data with ingredients
RECIPES = [
    {
        "doc_id": "recipe-r1",
        "ingredients": ["chicken breast", "rice", "broccoli", "olive oil", "salt", "pepper"]
    },
    {
        "doc_id": "recipe-r2",
        "ingredients": ["tortillas", "black beans", "bell peppers", "onion", "avocado", "lime", "cilantro"]
    },
    {
        "doc_id": "recipe-r3",
        "ingredients": ["ground turkey", "breadcrumbs", "egg", "parmesan cheese", "marinara sauce", "pasta"]
    },
    {
        "doc_id": "recipe-r4",
        "ingredients": ["salmon fillet", "sweet potatoes", "green beans", "lemon", "garlic", "olive oil"]
    },
    {
        "doc_id": "recipe-r5",
        "ingredients": ["elbow macaroni", "cheddar cheese", "milk", "butter", "flour", "breadcrumbs"]
    }
]

def main():
    # Get database URL
    dsn = os.getenv('DATABASE_URL')
    if not dsn:
        print("ERROR: DATABASE_URL not set")
        return 1

    # Handle SQLAlchemy-style prefix
    if dsn.startswith('postgresql+psycopg://'):
        dsn = dsn.replace('postgresql+psycopg://', 'postgresql://')

    print(f"Connecting to database...")
    conn = psycopg.connect(dsn, autocommit=True)
    cur = conn.cursor()

    # Update each recipe
    for recipe in RECIPES:
        doc_id = recipe['doc_id']
        ingredients = recipe['ingredients']

        print(f"Updating {doc_id} with {len(ingredients)} ingredients...")

        cur.execute("""
            UPDATE rag_documents
            SET meta = jsonb_set(
                meta,
                '{ingredients}',
                %s::jsonb
            )
            WHERE doc_id = %s
        """, (psycopg.types.json.Jsonb(ingredients), doc_id))

        print(f"  ✓ Updated {doc_id}")

    # Verify updates
    print("\nVerifying updates...")
    cur.execute("""
        SELECT doc_id, meta->>'title' as title, meta->'ingredients' as ingredients
        FROM rag_documents
        WHERE doc_id LIKE 'recipe-%'
        ORDER BY doc_id
    """)

    rows = cur.fetchall()
    print(f"\nFound {len(rows)} recipe documents:")
    for doc_id, title, ingredients in rows:
        ing_count = len(ingredients) if ingredients else 0
        print(f"  {doc_id}: {title} ({ing_count} ingredients)")

    cur.close()
    conn.close()

    print("\n✓ Recipe metadata update complete!")
    return 0

if __name__ == '__main__':
    exit(main())
