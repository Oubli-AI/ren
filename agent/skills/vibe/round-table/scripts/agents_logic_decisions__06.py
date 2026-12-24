frustration = response.results.get("frustration")
if frustration is None:
    print("frustration failed:", response.errors.get("frustration"))
else:
    print(frustration.value, frustration.probabilities)

