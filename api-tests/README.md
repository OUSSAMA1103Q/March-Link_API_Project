# MarchéLink API tests

These Postman files are the committed API collection and local environment.

- `MarcheLink.postman_collection.json`
- `MarcheLink.local.postman_environment.json`

Passwords and tokens in the committed environment are empty. Set `admin_email` and `admin_password` locally before a run. Do not commit those values.

`postman/` stays gitignored for any extra local copies.

Import both files, start the API on `http://127.0.0.1:5000`, then run the collection. Duplicate registration expects `Unable to complete registration`.

The Stock and catalogue folder checks that buyers and sellers cannot read admin stock or intelligence, and that an admin can list sections, stock, movements, intelligence, and habata workload. Seeded habata rows keep `max_concurrent_jobs` empty.
