"""
Backfill script to add default adult to existing user profiles.

This updates any user_profiles that have an empty or missing adults array
in their household JSONB field.
"""
import os
import psycopg

def main():
    dsn = os.getenv("DATABASE_URL")
    if dsn and dsn.startswith("postgresql+psycopg://"):
        dsn = dsn.replace("postgresql+psycopg://", "postgresql://")
    
    conn = psycopg.connect(dsn, autocommit=True)
    cur = conn.cursor()
    
    # Find profiles with missing or empty adults array
    cur.execute("""
        SELECT user_id, household 
        FROM user_profiles
        WHERE 
            household IS NULL 
            OR household = '{}'::jsonb
            OR NOT (household ? 'adults')
            OR jsonb_array_length(household->'adults') = 0
    """)
    
    profiles_to_update = cur.fetchall()
    print(f"Found {len(profiles_to_update)} profiles to update")
    
    for user_id, household in profiles_to_update:
        # Start with existing household or empty object
        if household is None or household == {}:
            new_household = {"adults": [{"name": "Me", "role": "parent"}], "kids": []}
        else:
            # Preserve existing data, just add/update adults
            new_household = dict(household)
            if 'adults' not in new_household or not new_household['adults']:
                new_household['adults'] = [{"name": "Me", "role": "parent"}]
            if 'kids' not in new_household:
                new_household['kids'] = []
        
        # Update the profile
        cur.execute("""
            UPDATE user_profiles 
            SET household = %s::jsonb, updated_at = NOW()
            WHERE user_id = %s
        """, (str(new_household).replace("'", '"'), user_id))
        
        print(f"✓ Updated user_id={user_id}")
    
    print(f"\n✅ Updated {len(profiles_to_update)} profiles")
    conn.close()

if __name__ == "__main__":
    main()
