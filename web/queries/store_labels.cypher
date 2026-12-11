// The store: every node label and how many nodes carry it (the page's Meta marker node left out).
MATCH (n) WHERE NOT n:Meta
RETURN labels(n)[0] AS label, count(*) AS n
ORDER BY label
