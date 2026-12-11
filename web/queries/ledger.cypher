// The Judgment Ledger in this store, counted live (Under the hood): the Judgments, the Decisions they are ON, how many
// of those every agent judged alike, how many Judgments overrode TailChain's own verdict, the agents and models that
// wrote them, and the ledger's commit counter and quorum from its Meta node (tailchain/ledger.py).
MATCH (m:Meta {key: 'ledger'})
MATCH (j:Judgment)-[:ON]->(d:Decision)
WITH m, d, collect(j) AS js
WITH m, d, js, size([j IN js WHERE j.verdict <> d.verdict]) AS overrode,
     reduce(s = [], j IN js | CASE WHEN j.verdict IN s THEN s ELSE s + j.verdict END) AS verdicts
WITH m, count(d) AS decisions, sum(size(js)) AS judgments, sum(overrode) AS overrode,
     sum(CASE WHEN size(js) >= 2 AND size(verdicts) = 1 THEN 1 ELSE 0 END) AS unanimous,
     sum(CASE WHEN size(js) >= 2 THEN 1 ELSE 0 END) AS multi,
     reduce(a = [], x IN collect([j IN js | j.by]) | a + x) AS bys,
     reduce(a = [], x IN collect([j IN js | j.model]) | a + x) AS models
UNWIND bys AS by
WITH m, decisions, judgments, overrode, unanimous, multi, models, collect(DISTINCT by) AS agents
UNWIND models AS model
RETURN m.n AS commits, m.quorum AS quorum, size(m.docket) AS docket, decisions, judgments, unanimous, multi,
       overrode, judgments - overrode AS agree, agents, collect(DISTINCT model) AS models, m.model AS run_model,
       m.cost_usd AS cost_usd, m.source AS source
