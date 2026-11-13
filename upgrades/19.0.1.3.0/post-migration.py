
def migrate(cr, version):
    cr.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'equipment_maintenance_request'
    """)
    columns = {row[0] for row in cr.fetchall()}

    if 'department_old' not in columns or 'area_old' not in columns:
        return

    cr.execute("""
        SELECT id, department_old, area_old
        FROM equipment_maintenance_request
        ORDER BY id
    """)
    tickets = cr.fetchall()

    department_cache = {}
    area_cache = {}

    for ticket_id, department_name, area_name in tickets:
        department_name = (department_name or '').strip()
        area_name = (area_name or '').strip()

        if not department_name and not area_name:
            continue

        if not department_name:
            department_name = 'Sin departamento'

        if department_name not in department_cache:
            cr.execute("""
                SELECT id FROM equipment_department
                WHERE name = %s
                ORDER BY id LIMIT 1
            """, (department_name,))
            result = cr.fetchone()

            if result:
                department_id = result[0]
            else:
                cr.execute("""
                    INSERT INTO equipment_department (name)
                    VALUES (%s)
                    RETURNING id
                """, (department_name,))
                department_id = cr.fetchone()[0]

            department_cache[department_name] = department_id

        department_id = department_cache[department_name]
        area_id = None

        if area_name:
            area_key = (department_id, area_name)

            if area_key not in area_cache:
                cr.execute("""
                    SELECT id FROM equipment_area
                    WHERE name = %s AND department_id = %s
                    ORDER BY id LIMIT 1
                """, (area_name, department_id))
                result = cr.fetchone()

                if result:
                    area_id = result[0]
                else:
                    cr.execute("""
                        INSERT INTO equipment_area (name, department_id)
                        VALUES (%s, %s)
                        RETURNING id
                    """, (area_name, department_id))
                    area_id = cr.fetchone()[0]

                area_cache[area_key] = area_id
            else:
                area_id = area_cache[area_key]

        cr.execute("""
            UPDATE equipment_maintenance_request
            SET department = %s, area = %s
            WHERE id = %s
        """, (department_id, area_id, ticket_id))

    # Los datos antiguos se conservan en las columnas *_old.
