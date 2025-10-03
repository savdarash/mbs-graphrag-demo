// Minimal demo rule graph
// MBS 23 (Level B consult) and MBS 36 (Level C consult) as examples

CREATE CONSTRAINT code_unique IF NOT EXISTS
FOR (c:MBSCode) REQUIRE c.code IS UNIQUE;

MERGE (c23:MBSCode {code:'23', desc:'Level B GP consult (10-20 min)'});
MERGE (c36:MBSCode {code:'36', desc:'Level C GP consult (20-40 min)'});

MERGE (r23:Rule {id:'r-23-duration', text:'Consult is between 10 and 20 minutes'})
MERGE (r23)-[:IMPLEMENTS]->(c23)

MERGE (r36:Rule {id:'r-36-duration', text:'Consult is between 20 and 40 minutes'})
MERGE (r36)-[:IMPLEMENTS]->(c36)

MERGE (d_10_20:Concept {name:'duration_10_20'})
MERGE (d_20_40:Concept {name:'duration_20_40'})
MERGE (after_hours:Concept {name:'after_hours'})

MERGE (r23)-[:TRIGGERS_ON]->(d_10_20)
MERGE (r36)-[:TRIGGERS_ON]->(d_20_40);
