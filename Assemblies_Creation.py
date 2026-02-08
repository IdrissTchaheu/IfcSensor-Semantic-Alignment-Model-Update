import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.api

# ================= CONFIGURATION =================
input_file = ""
output_file = " "

# Classes to scan
host_classes = ["IfcMember", "IfcBridgePart", "IfcBeam"] 

# The CORRECT Property Name
target_pset = "Data"
property_name = "Sensors_Instances_Hosted"
# =================================================

print(f"Loading {input_file}...")
model = ifcopenshell.open(input_file)

# 1. Index ALL Sensors
sensor_index = {}
sensors = model.by_type("IfcSensor")
for s in sensors:
    if s.Name:
        sensor_index[s.Name.strip()] = s

print(f"Indexed {len(sensor_index)} sensors.")

# 2. Gather Hosts
all_hosts = []
for class_name in host_classes:
    elements = model.by_type(class_name)
    all_hosts.extend(elements)

print(f"Scanning {len(all_hosts)} elements for '{property_name}'...")

assembly_counter = 1
assemblies_created = 0

for host in all_hosts:
    psets = ifcopenshell.util.element.get_psets(host)
    
    # Check Property
    if target_pset in psets and property_name in psets[target_pset]:
        raw_value = psets[target_pset][property_name]
        
        if raw_value:
            # Split comma-separated list
            target_names = [x.strip() for x in raw_value.split(',')]
            
            # Find matching sensors
            found_sensors = []
            for name in target_names:
                if name in sensor_index:
                    found_sensors.append(sensor_index[name])

            # Create Assembly if matches found
            if found_sensors:
                all_parts = [host] + found_sensors
                
                host_name = host.Name if host.Name else "Unnamed"
                assembly_name = f"{host_name}_ASB_{assembly_counter:02d}"
                
                sensor_list_str = ", ".join([s.Name for s in found_sensors])
                print(f"MATCH: [{host_name}] hosts [{sensor_list_str}] -> Creating {assembly_name}")

                # A. Create Assembly
                assembly = ifcopenshell.api.run("root.create_entity", model, 
                                                ifc_class="IfcElementAssembly", 
                                                name=assembly_name)
                assembly.ObjectType = "NOTDEFINED"
                assembly.PredefinedType = "ACCESSORY_ASSEMBLY"

                # B. Assign to Level (Fixes "Not in Project")
                container = ifcopenshell.util.element.get_container(host)
                if not container:
                    container = model.by_type("IfcSite")[0] 
                
                ifcopenshell.api.run("spatial.assign_container", model, 
                                     relating_structure=container, 
                                     products=[assembly])

                # C. Aggregate (Fixes Hierarchy)
                ifcopenshell.api.run("aggregate.assign_object", model, 
                                     relating_object=assembly, 
                                     products=all_parts)

                assembly_counter += 1
                assemblies_created += 1

if assemblies_created > 0:
    print(f"Success! Created {assemblies_created} assemblies.")
    model.write(output_file)
else:
    print("No matching relationships found.")