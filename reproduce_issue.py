from app.utils import get_product_by_name, load_products

# Test with the exact string from the logs
title_from_log = "Maggi Noodles (140g)"
print(f"Testing title: '{title_from_log}'")

product = get_product_by_name(title_from_log)
print(f"Result: {product}")

# Test with a potentially truncated name (simulated)
long_name_product = next((p for p in load_products() if len(p['name']) > 24), None)
if long_name_product:
    full_name = long_name_product['name']
    truncated_name = full_name[:24]
    print(f"\nTesting truncated: '{truncated_name}' (Full: '{full_name}')")
    result_trunc = get_product_by_name(truncated_name)
    print(f"Result Truncated: {result_trunc}")
else:
    print("\nNo long product names found to test truncation.")
