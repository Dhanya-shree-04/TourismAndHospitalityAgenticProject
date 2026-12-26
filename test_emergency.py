from agents.emergency.agent import emergency_agent


print("===== EMERGENCY AGENT =====")

destination = input("Enter destination: ")
travelers = input("Enter number of travelers: ")

print("\nEmergency Type:")
print("1. Medical Emergency")
print("2. Accident")
print("3. Safety Issue")
print("4. Fire")
print("5. Lost / Missing")
print("6. Other")

choice = input("\nSelect emergency type (1-6): ")

emergency_types = {
    "1": "Medical Emergency",
    "2": "Accident",
    "3": "Safety Issue",
    "4": "Fire",
    "5": "Lost / Missing",
    "6": "Other"
}

emergency_type = emergency_types.get(choice, "Other")

print("\nProcessing emergency request...")

result = emergency_agent(
    destination,
    travelers,
    emergency_type
)

if result:

    print("\n===== EMERGENCY ALERT =====")

    print("Emergency ID :", result["emergency_id"])
    print("Type         :", result["emergency_type"])
    print("Destination  :", result["destination"])
    print("Travelers    :", result["travelers"])

    print("\nMessage:")
    print(result["emergency_message"])

    print("\nEmergency Contacts:")
    for number, service in result["emergency_contacts"].items():
        print(f"{number} - {service}")

    print("\nQR Emergency Card:")
    print(result["qr_code"])

    print("\n===== EMERGENCY AGENT COMPLETED =====")

else:
    print("\nFailed to process emergency.")