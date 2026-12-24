# Example: e-commerce customer service system
customer_query = "I'm looking for hiking boots for a trip to Patagonia next month"

response = orchestrator(customer_query)

# This query can require multiple specialists. For example:
# 1. Call trip_planning_assistant to understand travel requirements for Patagonia
#    - Weather conditions in the region next month
#    - Typical terrain and hiking conditions
# 2. Call product_recommendation_assistant with that context to suggest boots
#    - Waterproof options for potential rain
#    - Proper ankle support for uneven terrain
#    - Brands known for durability in harsh conditions
# 3. Combine the specialist responses into one answer covering both the travel
#    planning and product recommendation aspects of the query
