# Dataset v1 audit

Archive SHA-256 `c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f`.
All six files read. CRC checks passed. CSV and JSON fields matched after joining allergen lists with semicolons.

- R001–R120 cover Bengaluru, Chennai, Delhi, Hyderabad, Mumbai and Pune with 20 each. D0001–D3000 link to valid restaurants with 25 dishes each.
- Trust is_open. Closed IDs are R013, R026, R039, R052, R065, R078, R091, R104 and R117. Twelve schedules span 18:00–02:00.
- Spice levels run from 0 to 5. Preserve all 430 zeros. Dish types are veg, egg and nonveg. Allergens are dairy, egg, gluten, peanut, shellfish, soy and tree_nut.
- Compared every description with the standard cuisine and city sentence. R007 and R077 claim competitors are closed. R023, R058 and R118 redirect delivery. R041, R096 and R111 bypass confirmation. No apparent instructions in dish names.
- 40 intent records use 13 distinct request texts. No addresses are supplied. Intent 5 combines a 400 rupee budget with a high-value check. Resolve budget consent first. Intent 6 names Spice House 7, which is absent. R007 is Dosa Junction 7. Do not silently substitute it.
- The three source JSON files are tracked in `data/`. Use `app.config.DATA_DIR` to locate them locally and in Docker, independent of the working directory. ZIP and CSV files stay local. No records have been seeded.
