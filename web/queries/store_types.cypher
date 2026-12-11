// The store: every relationship type and how many relationships it has.
MATCH ()-[r]->()
RETURN type(r) AS type, count(*) AS n
ORDER BY type
