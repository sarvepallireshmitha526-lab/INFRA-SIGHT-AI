
from database.connection import get_connection


def create_grid_connectivity_table():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS grid_connectivity_assessments (
                connectivity_assessment_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,

                nearest_substation VARCHAR(200) NOT NULL,

                substation_voltage_kv NUMERIC(10, 2) NOT NULL,

                connection_voltage_kv NUMERIC(10, 2) NOT NULL,

                distance_km NUMERIC(10, 2) NOT NULL,

                grid_operator VARCHAR(200) NOT NULL,

                available_capacity_mw NUMERIC(12, 2) NOT NULL,

                connection_type VARCHAR(50) NOT NULL
                    CHECK (
                        connection_type IN (
                            'Transmission',
                            'Distribution'
                        )
                    ),

                assessment_status VARCHAR(30) NOT NULL DEFAULT 'Pending'
                    CHECK (
                        assessment_status IN (
                            'Pending',
                            'Feasible',
                            'Not Feasible',
                            'Needs Review'
                        )
                    ),

                assessor_name VARCHAR(150) NOT NULL,

                assessment_remarks TEXT,

                assessed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_grid_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE,

                CONSTRAINT chk_substation_voltage
                    CHECK (substation_voltage_kv > 0),

                CONSTRAINT chk_connection_voltage
                    CHECK (connection_voltage_kv > 0),

                CONSTRAINT chk_distance
                    CHECK (distance_km >= 0),

                CONSTRAINT chk_available_capacity
                    CHECK (available_capacity_mw >= 0)
            );
        """)

        connection.commit()

        print("Grid connectivity assessment table created successfully!")

    except Exception:

        if connection:
            connection.rollback()

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":
    create_grid_connectivity_table()
