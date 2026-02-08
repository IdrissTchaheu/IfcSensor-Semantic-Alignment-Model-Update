# IFC Model Manipulation Scripts

This repository contains two Python scripts for manipulating IFC (Industry Foundation Classes) models, specifically for  semantically nested sensors within host elements using IfcElementAssembly to ensure logical hierarchy.  Updates the IFC model by directly querying the sensor database and modifying the IFC file. These scripts are designed to work with IFC files generated from BIM (Building Information Modeling) software.

## Scripts

### 1. `Assemblies_Creation.py`

This script reads an IFC model and creates `IfcElementAssembly` entities to group structural elements (like beams or bridge parts) with the sensors that are hosted on them.

#### How it Works

1.  **Loads an IFC Model**: Reads an input IFC file specified by the user.
2.  **Indexes Sensors**: Scans the model for all `IfcSensor` elements and creates a quick-access index of them based on their names.
3.  **Scans Host Elements**: Iterates through a predefined list of "host" element types (e.g., `IfcMember`, `IfcBridgePart`, `IfcBeam`).
4.  **Finds Sensor Relationships**: For each host element, it looks for a specific property set (default: "Data") and a property (default: "Sensors_Instances_Hosted"). This property is expected to contain a comma-separated list of sensor names.
5.  **Creates Assemblies**: If a host element has the sensor relationship property, the script finds the corresponding `IfcSensor` objects and creates a new `IfcElementAssembly` to group the host and its sensors.
6.  **Saves the New Model**: Writes the modified model, including the new assemblies, to a specified output file.

![Methodology Flowchart for Assemblies_Creation.py](Assemblies_Creation.jpg)

#### Configuration

Before running, you must configure the following variables at the top of the script:

-   `input_file`: Path to the source IFC model.
-   `output_file`: Path where the modified IFC model will be saved.
-   `host_classes`: A list of IFC classes to scan for sensor relationships (e.g., `["IfcMember", "IfcBridgePart"]`).
-   `target_pset`: The name of the Property Set that contains the sensor hosting information.
-   `property_name`: The name of the property within `target_pset` that holds the comma-separated sensor names.

### 2. `Update_Model_With_Latest_Data.py`

This script connects to a MySQL database to fetch the latest sensor readings and updates the corresponding properties of `IfcSensor` elements in an IFC model.

#### How it Works

1.  **Connects to Database**: Establishes a connection to a MySQL database using credentials provided in the script.
2.  **Fetches Sensor Data**: Executes a SQL query to retrieve the most recent data for each sensor from a table named `latest_sensors_data`.
3.  **Loads IFC Model**: Reads the target IFC file.
4.  **Updates Sensor Properties**: For each row of data fetched from the database, it:
    *   Finds the corresponding `IfcSensor` element in the model by its name.
    *   Identifies the correct IFC Property Set (`PSet`) and property name based on a predefined mapping (`PSET_MAPPING`).
    *   Updates the `NominalValue` of the target property with the new sensor reading.
    *   Updates the `AssessmentDate` property in the `Pset_Condition` property set.
5.  **Saves the Updated Model**: Saves the modified IFC model to a new file.

![Methodology Flowchart for Update_Model_With_Latest_Data.py](Update_Model_With_Latest_Data.jpg)

#### Configuration

Before running, you must configure the following variables at the top of the script:

-   `DB_CONFIG`: A dictionary containing the MySQL database connection details (`host`, `user`, `password`, `database`).
-   `IFC_FILE_PATH`: Path to the source IFC model that will be updated.
-   `OUTPUT_IFC_PATH`: Path where the updated IFC model will be saved.
-   `PSET_MAPPING`: A dictionary that maps the `property_name` from the database to the corresponding IFC Property Set name (e.g., `'SetPointTemperature': 'Pset_SensorTypeTemperatureSensor'`).

## Requirements

These scripts require the following Python libraries to be installed:

-   `ifcopenshell`: For reading, writing, and manipulating IFC files.
-   `mysql-connector-python`: For connecting to the MySQL database.

You can install them using pip:

```bash
pip install ifcopenshell mysql-connector-python
```

## Usage

1.  **Configure the scripts**: Open each Python file and fill in the configuration variables as described above.
2.  **Run the script**: Execute the scripts from your terminal.

    For creating assemblies:
    ```bash
    python Assemblies_Creation.py
    ```

    For updating from the database:
    ```bash
    python Update_Model_With_Latest_Data.py
    ```
