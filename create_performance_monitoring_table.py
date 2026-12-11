
from database.connection import get_connection


def create_performance_monitoring_table():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS solar_performance_monitoring (

                monitoring_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,

                installation_id INTEGER NOT NULL,

                monitoring_date DATE NOT NULL,

                energy_generated_mwh NUMERIC(12, 2) NOT NULL
                    CHECK (energy_generated_mwh >= 0),

                expected_generation_mwh NUMERIC(12, 2) NOT NULL
                    CHECK (expected_generation_mwh > 0),

                performance_ratio NUMERIC(6, 2) NOT NULL
                    CHECK (performance_ratio >= 0),

                plant_availability NUMERIC(5, 2) NOT NULL
                    CHECK (plant_availability >= 0
                           AND plant_availability <= 100),

                monitoring_status VARCHAR(30) NOT NULL
                    DEFAULT 'Normal'
                    CHECK (monitoring_status IN (
                        'Normal',
                        'Underperforming',
                        'Critical',
                        'Needs Review'
                    )),

                performance_remarks TEXT,

                recorded_by VARCHAR(150) NOT NULL,

                recorded_at TIMESTAMP NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_performance_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE,

                CONSTRAINT fk_performance_installation
                    FOREIGN KEY (installation_id)
                    REFERENCES solar_installations(installation_id)
                    ON DELETE CASCADE
            );
        """)

        connection.commit()

        print("Solar performance monitoring table created successfully!")

    except Exception as error:

        if connection:
            connection.rollback()

        print("Error creating performance monitoring table:")
        print(error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":
    create_performance_monitoring_table()
