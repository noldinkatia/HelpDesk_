
def migrate(cr, version):
    
    cr.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'equipment_maintenance_request'
    """)
    columns = {row[0] for row in cr.fetchall()}

    if 'department' in columns and 'department_old' not in columns:
        cr.execute("""
            ALTER TABLE equipment_maintenance_request
            RENAME COLUMN department TO department_old
        """)

    if 'area' in columns and 'area_old' not in columns:
        cr.execute("""
            ALTER TABLE equipment_maintenance_request
            RENAME COLUMN area TO area_old
        """)
