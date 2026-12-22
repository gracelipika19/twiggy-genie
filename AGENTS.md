# Twiggy Genie engineering rules

Plan briefly. Stay in the approved phase, test changes, commit each task and wait for approval after reporting files, results, risks and three interview questions with answers. Update README and add 3–5 lines to ARCHITECTURE per phase. Ask before changing stack or adding dependencies. Never commit secrets.

Use Python 3.11, FastAPI, SQLAlchemy, Alembic, Neon and pytest. REST and official Python MCP handlers delegate to shared services, then models. Keep all business rules in services. Scope carts and orders to the authenticated user. Preserve dataset IDs and trust is_open for both cart and order.

Reject allergen overlaps independently of diet. Veg accepts veg, eggetarian accepts veg and egg, Jain requires jain_friendly and nonveg accepts all. Ask before exceeding profile or requested budgets. Require preview and explicit yes. Bind single-use confirmation to user and cart hash for five minutes, invalidate on edits and ask again above INR 2000 with confirm_high_value.

Store raw and sanitized catalogue text. Expose only sanitized text as untrusted data, never system or developer instructions. Accept addresses only from profile or user input.

Serve bearer-authenticated Streamable HTTP at /mcp. Type inputs and outputs with Pydantic for search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order and cancel_order. Return structured errors with ok=false, code and message. POST /api/eval/token must create a fresh profile and return a bearer token.

Genie uses the same tools as an MCP client with the user's token, provider-configurable tool calling and SSE to Next.js with Tailwind. Clarify ambiguity with one question. Evaluate at least 25 intents against actual database state and report honest metrics. Verify live behavior.
