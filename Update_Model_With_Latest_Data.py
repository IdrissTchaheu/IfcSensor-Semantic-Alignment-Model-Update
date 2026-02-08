import ifcopenshell
import ifcopenshell.util.element
import mysql.connector
import os

# ============================================================================
# Database connection configuration
# ============================================================================
DB_CONFIG = {
    'host': '',
    'user': '',
    'password': '',
    'database': '' 
}

IFC_FILE_PATH = '' 
OUTPUT_IFC_PATH = ''

# Mapping: Database Property Name -> Target IFC Property Set Name

PSET_MAPPING = {
    'SetPointTemperature': 'Pset_SensorTypeTemperatureSensor',
    'SetPointHumidity': 'Pset_SensorTypeHumiditySensor',
    'SetPointLevel': 'Pset_SensorTypeLevelSensor',
    'SetPointStrain': 'MyPset_SensorTypeStrainSensor',
    'SetPointDisplacement': 'MyPset_SensorTypeDisplacementSensor',
    'SetPointAcceleration': 'MyPset_SensorTypeAccelerationSensor',
    'SetPointTiltAngleX': 'MyPset_SensorTypeInclinometer',
    'SetPointTiltAngleY': 'MyPset_SensorTypeInclinometer',
    'SetPointTiltAngleZ': 'MyPset_SensorTypeInclinometer',
}

# Date Update Configuration
DATE_PSET_NAME = 'Pset_Condition'
DATE_PROPERTY_NAME = 'AssessmentDate'

# ============================================================================
# HELPER FUNCTIONS 
# ============================================================================

def find_existing_pset(element, pset_name):
    """
    Searches for an EXISTING Property Set by name.
    Returns the Pset object if found, otherwise returns None.
    """
    if not element:
        return None
        
    for definition in element.IsDefinedBy:
        if definition.is_a('IfcRelDefinesByProperties'):
            property_set = definition.RelatingPropertyDefinition
            if property_set.is_a('IfcPropertySet') and property_set.Name == pset_name:
                return property_set
    return None

def update_existing_property(model, pset, prop_name, value, value_type="IfcReal"):
    """
    Updates an EXISTING property within a Pset.
    Does NOT create the property if it is missing.
    """
    if not pset or not pset.HasProperties:
        return False

    # Search for the property inside the Pset
    for prop in pset.HasProperties:
        if prop.Name == prop_name:
            # We found the property, now update its value
            
            # Create the correct IFC value type
            if value_type == "IfcReal":
                # Convert to float, defaulting to 0.0 if None
                clean_val = float(value) if value is not None else 0.0
                ifc_value = model.create_entity("IfcReal", clean_val)
            else:
                # Convert to string
                clean_val = str(value) if value is not None else ""
                ifc_value = model.create_entity("IfcLabel", clean_val)

            # Assign the new value
            prop.NominalValue = ifc_value
            return True
            
    return False

# ============================================================================
# MAIN LOGIC
# ============================================================================

def connect_to_database():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        print("STEP 1: Connected to MySQL database.")
        return connection
    except mysql.connector.Error as err:
        print(f"STEP 1: Database Error: {err}")
        return None

def fetch_latest_sensor_data(connection):
    if not connection: return []
    cursor = connection.cursor(dictionary=True)
    query = """
        SELECT sensor_name, Ifcname, property_name, date, value
        FROM latest_sensors_data
    """
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        print(f"STEP 2: Fetched {len(results)} rows from database.")
        return results
    except Exception as e:
        print(f" STEP 2: Error fetching data: {e}")
        return []
    finally:
        cursor.close()

def update_ifc_model(ifc_file_path, sensor_data):
    if not os.path.exists(ifc_file_path):
        print(f" STEP 3: File not found: {ifc_file_path}")
        return False

    print(f" STEP 3: Loading IFC model: {ifc_file_path}...")
    model = ifcopenshell.open(ifc_file_path)
    
    # Cache sensors by Name for speed
    elements_by_name = {}
    for elem in model.by_type("IfcSensor"):
        if elem.Name:
            elements_by_name[elem.Name] = elem

    print(f"   -> Found {len(elements_by_name)} sensors in the IFC file.")
    
    updates_count = 0
    missed_count = 0
    
    for row in sensor_data:
        ifc_name = row['Ifcname']
        prop_name = row['property_name']
        val = row['value']
        date_val = row['date']
        
        # 1. Find the element
        element = elements_by_name.get(ifc_name)
        if not element:
            # print(f" Sensor '{ifc_name}' not found.") # Uncomment to debug
            continue
            
        # 2. Update Main Value (e.g., Temperature)
        target_pset_name = PSET_MAPPING.get(prop_name)
        if target_pset_name:
            pset = find_existing_pset(element, target_pset_name)
            if pset:
                updated = update_existing_property(model, pset, prop_name, val, "IfcReal")
                if updated:
                    updates_count += 1
                else:
                    print(f" Property '{prop_name}' not found in Pset '{target_pset_name}' for {ifc_name}")
                    missed_count += 1
            else:
                print(f" Pset '{target_pset_name}' not found on {ifc_name}")
                missed_count += 1
            
        # 3. Update Assessment Date
        date_pset = find_existing_pset(element, DATE_PSET_NAME)
        if date_pset:
            update_existing_property(model, date_pset, DATE_PROPERTY_NAME, date_val, "IfcLabel")
        else:
            # Only print if you really expect it to be there
            pass

    print(f"STEP 3: Successfully updated {updates_count} properties.")
    if missed_count > 0:
        print(f" STEP 3: Skipped {missed_count} updates (Pset or Property missing).")
    
    # 4. Save the file
    print(f" STEP 4: Saving to {OUTPUT_IFC_PATH}...")
    model.write(OUTPUT_IFC_PATH)
    print(" SUCCESS: Model saved.")
    return True

# ============================================================================
# EXECUTION
# ============================================================================
if __name__ == "__main__":
    conn = connect_to_database()
    if conn:
        data = fetch_latest_sensor_data(conn)
        conn.close()
        
        if data:
            update_ifc_model(IFC_FILE_PATH, data)
        else:
            print("No data found in database.")