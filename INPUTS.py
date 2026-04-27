DB_SCHEMA = """CREATE TABLE `aisle` (
  `aisle_id` smallint(6) NOT NULL,
  `aisle` varchar(29) NOT NULL
)

CREATE TABLE `department` (
  `department_id` tinyint(4) NOT NULL,
  `department` varchar(15) NOT NULL
)

CREATE TABLE `order` (
  `order_id` int(11) NOT NULL,
  `user_id` mediumint(9) NOT NULL,
  `order_number` smallint(6) DEFAULT NULL,
  `order_dow` tinyint(4) DEFAULT NULL,
  `order_hour_of_day` tinyint(4) DEFAULT NULL,
  `days_since_prior_order` varchar(4) DEFAULT NULL
)

CREATE TABLE `product` (
  `product_id` mediumint(9) NOT NULL,
  `product_name` varchar(159) NOT NULL,
  `aisle_id` smallint(6) NOT NULL,
  `department_id` tinyint(4) NOT NULL,
  FOREIGN KEY (`aisle_id`) REFERENCES `aisle`(`aisle_id`),
  FOREIGN KEY (`department_id`) REFERENCES `department`(`department_id`)
)

CREATE TABLE `order-product` (
  `order_id` int(11) NOT NULL,
  `product_id` mediumint(9) NOT NULL,
  `add_to_cart_order` smallint(6) DEFAULT NULL,
  `reordered` tinyint(4) DEFAULT NULL,
  FOREIGN KEY (`order_id`) REFERENCES `order`(`order_id`),
  FOREIGN KEY (`product_id`) REFERENCES `product`(`product_id`)
)"""

DB_SCHEMA_2 = """CREATE TABLE affiliation (
    aff_id INTEGER NOT NULL,
    title TEXT,
    description TEXT,
    PRIMARY KEY (aff_id)
);

CREATE TABLE affiliationrel (
    aff_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    affiliation_strength TEXT,
    PRIMARY KEY (aff_id, agent_id),
    FOREIGN KEY (aff_id) REFERENCES affiliation(aff_id),
    FOREIGN KEY (agent_id) REFERENCES agent(agent_id)
);

CREATE TABLE securityclearance (
    sc_id INTEGER NOT NULL,
    sc_level TEXT,
    description TEXT,
    PRIMARY KEY (sc_id)
);

CREATE TABLE agent (
    agent_id INTEGER NOT NULL,
    first TEXT,
    middle TEXT,
    last TEXT,
    address TEXT,
    city TEXT,
    country TEXT,
    salary INTEGER,
    clearance_id INTEGER,
    PRIMARY KEY (agent_id),
    FOREIGN KEY (clearance_id) REFERENCES securityclearance(sc_id)
);

CREATE TABLE team (
    team_id INTEGER NOT NULL,
    name TEXT,
    meeting_frequency TEXT,
    PRIMARY KEY (team_id)
);

CREATE TABLE mission (
    mission_id INTEGER NOT NULL,
    name TEXT,
    access_id INTEGER,
    team_id INTEGER,
    mission_status TEXT,
    PRIMARY KEY (mission_id),
    FOREIGN KEY (access_id) REFERENCES securityclearance(sc_id),
    FOREIGN KEY (team_id) REFERENCES team(team_id)
);

CREATE TABLE language (
    lang_id INTEGER NOT NULL,
    language TEXT,
    PRIMARY KEY (lang_id)
);

CREATE TABLE languagerel (
    lang_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    PRIMARY KEY (lang_id, agent_id),
    FOREIGN KEY (lang_id) REFERENCES language(lang_id),
    FOREIGN KEY (agent_id) REFERENCES agent(agent_id)
);

CREATE TABLE skill (
    skill_id INTEGER NOT NULL,
    skill TEXT,
    PRIMARY KEY (skill_id)
);

CREATE TABLE skillrel (
    skill_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    PRIMARY KEY (skill_id, agent_id),
    FOREIGN KEY (skill_id) REFERENCES skill(skill_id),
    FOREIGN KEY (agent_id) REFERENCES agent(agent_id)
);

CREATE TABLE teamrel (
    team_id INTEGER NOT NULL,
    agent_id INTEGER NOT NULL,
    PRIMARY KEY (team_id, agent_id),
    FOREIGN KEY (team_id) REFERENCES team(team_id),
    FOREIGN KEY (agent_id) REFERENCES agent(agent_id)
);"""

BASIC_RUBRIC = """To assign the proper grade, you need to follow the general rules and the grading criteria for the specific query. The general rules:
  1. Remove 1% for each minor typo(a maximum of 5%). If a typo exists, penalize the typo but grade the statement with the typo as if it there was not a typo.  
  2. Remove 10% (a maximum of 10%) for unnecessary complex components (For example: CTEs, Sub-Queries when not needed, etc.). For example, if the professor's correct query does not have subqueries, but the student's query does indeed have subquries and if it does the same thing as the correct query, this would be considered an unnecessary complex component. Remember, if the student factored an INNER JOIN into FROM and WHERE, that would evaluate to the same complexity and should not be considered as an unnecessary complex component.
  3. Remove 10% for each extra statement or SQL Keyword/Aggregate Functions(DISTINCT, MAX, etc.) in the query (a maximum of 10%). For example, for an extra JOIN statement that is not needed or an extra HAVING or WHERE predicate is considered an extra statement that is not required for the question or correct query. Remember this is not the same as unnecessary complex. If a student includes ORDER BY unnecessarily (not required by rubric or question), this should not be penalized.
  4. Remember for a particular error in the student's query, rules #2, #3, or #4 are exclusively applied. For example, an extra JOIN statement would only recieve a penalty from rule #4 not rule #2 or #3.
  5. If 2 or more students submit the same query, they should always get the same grade.
  6. If the SELECT statement has extra columns/fields that is not required by the question or the provided professor's correct query, remove 5% for each extra field from the student (a maximum of 10%). Remember this only applied to the SELECT statement that affects the output (typically the Outer Query SELECT Statement).
  7. If the SELECT statement has the right columns/fields but in the wrong order, remove 5% for each column/field that is in the wrong place(a maximum of 10%) from the student. If and only if there exists extra columns/fields and that is the only reason that leads to incorrect order, then do not double penalize the student for the incorrect order. Similarly if and only if the required columns/fields are missing and that is the only reason that leads to incorrect order, then do not double penalize the student for the incorrect order.
  8. For a JOIN statement, if a student's query employs a JOIN construct that is logically equivalent to the specified JOIN (for example, using NATURAL JOIN in place of INNER JOIN), award full credit for that JOIN statement as specified in the question specific rubric.
  9. For a JOIN statement, for each incorrect join type, remove the entire weight it is assigned, even if the table and condition are correct.
  10. For a WHERE/HAVING statement, remove 5%(a maximum of 20%) for each incorrect logical operator that connects the predicates.
  11. For a WHERE/HAVING statement, remove a maximum of 5% if the predicates uses "=" instead of "like" or vice versa even if this mistake was made multiple times by the student.
  12. If a student's query employs a logically equivalent construct to the specified requirement, award full credit for that component or statement. For example, if DISTINCT is required but the student uses GROUP BY to achieve the same result, they must still get the full points for DISTINCT. This applies to all query-specific components or statements, such as using an alternative set operation or join type that yields the same logical outcome.
  13. This rule only applies to queries that have Inner-Query mentioned in the grading criteria. If a statement (example, SELECT, WHERE, GROUP BY) allocated to the inner query is instead placed in the outer query (or vice versa) but still achieves the same logical result, award the points specified in the query-specific rule. For example, if a GROUP BY that was expected in an inner query appears in the outer query with identical outcome, the student should still receive full credit. This applies to any clause shifted between inner and outer queries without changing the final logic.
  14. For any statement (WHERE, JOIN, HAVING, etc.), if the grading criteria assigns weight to individual components (such as predicates in WHERE, conditions in JOIN, or predicates in HAVING), and if a student makes a mistake only in the individual component, then remove only the weight assigned to the individual components not the entire statement.
  15. The grading criteria for the specific query below is based on the professor provided correct query. For example, if the grading criteria for the specific query has a weight for the WHERE statement with the weight being equally distributed accross predicates, it is referring to the WHERE statement and it's predicates in the professor provided query.

The grading criteria for the specific query:

"""

RUBRIC_BY_QUESTION_HW1 = [
  # Q1
  """
  SELECT: The SELECT statement is worth up to 25% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 20%. The student should get the remaining 5% if and only if the correct column/field is mentioned.
  FROM: The FROM statement is worth up to 25% of the overall grade. The student should get all 25% if and only if the FROM statement exists with the correct table selected.
  GROUP BY: The GROUP BY statement is worth up to 50% of the overall grade. The student should get all 50% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q2
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get all 20% if the aggregate function COUNT() is used correctly.
  FROM: The FROM statement is worth up to 20% of the overall grade. The student should get all 20% if the the correct table is selected.
  WHERE: The WHERE statement is worth up to 60% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q3
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 15%. The student should get the remaining 5% if and only if the correct column/field is mentioned.
  FROM: The FROM statement is worth up to 20% of the overall grade. The student should get all 20% if the the correct table is selected.
  GROUP BY: The GROUP BY statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the GROUP BY statement exists with the correct field.
  HAVING: The HAVING statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the entire predicate.
  """,
  # Q4
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. The student should get all 30% if and only if all the columns/fields are correctly mentioned. Each column/field have the same weight.
  JOIN: The JOIN statement is worth up to 40% of the overall grade. The student should get 20% for joining the right table and 20% for joining the table on the right condition.
  WHERE: The WHERE statements are worth up to 30% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q5
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get all 10% if the right column is present in the SELECT statement.
  JOIN: The JOIN statement is worth up to 70% of the overall grade. The student should get 35% for joining the right table and 35% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the entire predicate.
  """,
  # Q6
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get all 10% if the right column is present in the SELECT statement.
  JOIN: The JOIN statement is worth up to 30% of the overall grade. The student should get 15% for joining the right table and 15% for joining the table on the right condition.
  GROUP BY: The GROUP BY statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the GROUP BY statement exists with the correct field.
  HAVING: The HAVING statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the entire predicate.
  """,
  # Q7
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has mentioned the keyword "DISTINCT" then the student should get 20%. The student should get the remaining 10% if and only if the two columns/fields are correctly mentioned. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 50% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 12.5% for joining the right table or equivalent and 12.5% for joining the table on the right condition or equivalent.
  WHERE: The WHERE statements are worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote all predicates. Each predicate have the same weight.
  """,
  # Q8
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. If the student's query has mentioned the keyword "DISTINCT" then the student should get 10%. The student should get the remaining 10% if and only if the four columns/fields are correctly mentioned. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 60% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
  WHERE: The WHERE statements are worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote all predicates. Each predicate have the same weight.
  """,
  # Q9
  """
  SELECT: The SELECT statement is worth up to 40% of the overall grade. If the student's query has used the right formula as seen in the correct query, the student should get 30%. The student should get the remaining 10% if and only if the correct column/field is mentioned.
  JOIN: The JOIN statement is worth up to 20% of the overall grade. The student should get 10% for joining the right table and 10% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the predicate.
  GROUP BY: The GROUP BY statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q10
  """
  SELECT: The SELECT statement is worth up to 40% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 15%. If the student's query has mentioned the keyword "DISTINCT" on the right column/field then the student should get 15%. The student should get the remaining 10% if and only if the query selects the right column/field.
  JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
  GROUP BY: The GROUP BY statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the GROUP BY statement exists with the correct field.
  HAVING: The HAVING statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the entire predicate.
  """,
  # Q11
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 20%. The student should get the remaining 10% if and only if the query selects the other right column/field.
  JOIN: The JOIN statement is worth up to 20% of the overall grade. The student should get 10% for joining the right table and 10% for joining the table on the right condition.
  GROUP BY: The GROUP BY statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the GROUP BY statement exists with the correct field.
  ORDER BY: THE ORDER BY statement is worth up to 15%. The student should get 5% for ordering by the right column/field. The student should get the remaining 10% for ordering by the correct order.
  LIMIT: The LIMIT statement is worth up to 15%. The student should get all 15% if and only if the LIMTI statement exists with the correct number.
  """,
  # Q12
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the four columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  FROM: The FROM statement is worth up to 15% of the overall grade. The student should get all 15% if the both the correct tables are selected. Each table in the FROM statement have the same weight.
  WHERE: The WHERE statements are worth up to 75% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q13
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get the 20% if and only if the correct field is mentioned.
  INTERSECT: The INTERSECT keyword or any equivalent logic that evaluates to the same result as using INTERSECT is worth up to 40% of the overall grade. If the student mentions INTERSECT inbetween two queries, give the student the entire 40%.
  JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q14
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" then the student should get 5%. The student should get the remaining 5% if and only if the two columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  SELF JOIN 1: The SELF JOIN statements for table `order-product` are worth up to 40% of the overall grade. The student should get 10% for joining the right table and 30% for joining the table on the right conditions. Each JOIN condition have the same weight.
  SELF JOIN 2: The other SELF JOIN statements for table `product` are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
  GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct fields.
  HAVING: The HAVING statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the entire predicate.
  """,
  # Q15
  """
  SELECT: The SELECT statement is worth up to 15% of the overall grade. The student should get the 15% if and only if the correct field is mentioned.
  EXCEPT: The EXCEPT keyword or any equivalent logic that evaluates to the same result as using EXCEPT is worth up to 50% of the overall grade.
  JOIN: The JOIN statement is worth up to 30% of the overall grade. The student should get 15% for joining the right table and 15% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 5% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """
]

RUBRIC_BY_QUESTION_HW2 = [
  # Q1
  """
  Outer-Query(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the four columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statement is worth up to 10% of the overall grade. For the JOIN statement, the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all of the 20% if and only if the student correctly wrote the predicate.
  Inner-Query(Worth up to 60%):
    SELECT: The SELECT statement is worth up to 40% of the overall grade. If the student's query has mentioned the aggregate function "MAX()" and is using the aggregate function on the right column/field or any equivalent logic that evaluates to the same result as using "MAX()" then the student should get the complete 40%.
    JOIN: The JOIN statement is worth up to 20% of the overall grade. For the JOIN statement, the student should get 10% for joining the right table and 10% for joining the table on the right condition.
  """,
  # Q2
  """
  Outer-Query(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the five columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statements are worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight. Additionally, for each incorrect logical operator that connects the predicates, penalize the student 5%.
  Inner-Query(Worth up to 60%):
    SELECT: The SELECT statement is worth up to 20% of the overall grade. If the student's query has mentioned the aggregate function "MAX()" and is using the aggregate function on the right column/field or any equivalent logic that evaluates to the same result as using "MAX()" then the student should get the complete 20%.
    JOIN: The JOIN statement is worth up to 10% of the overall grade. For the JOIN statement, the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 30% of the overall grade. The student should get all of the 30% if and only if the student correctly wrote the predicate.
  """,
  # Q3
  """
  Outer-Query(Worth up to 60%):
    SELECT: The SELECT statement is worth up to 6% of the overall grade. The student should get the 6% if and only if the six columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    FROM: The FROM statement is worth up to 4% of the overall grade. The student should get the 4% if and only if the right table is correctly selected in the FROM statement.
    WHERE: The WHERE statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the predicate.
    ORDER BY: THE ORDER BY statement is worth up to 20%. The student should get 10% for ordering by the right columns/fields in the right order. Each column/field have the same weight. The student should get the remaining 10% for ordering by the correct order.
  Inner-Query(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. The student should get all 5% if the right column is present in the SELECT statement.
    FROM: The FROM statement is worth up to 5% of the overall grade. The FROM statement is worth 5% of the overall grade. The student should get all 5% if and only if the FROM statement exists with the correct table selected.
    GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct field.
    ORDER BY: THE ORDER BY statement is worth up to 10%. The student should get 5% for ordering by the right column/field. The student should get the remaining 5% for ordering by the correct order.
    LIMIT: The LIMIT statement is worth up to 10%. The student should get all 10% if and only if the LIMTI statement exists with the correct number.
  """,
  # Q4
  """
  Outer-Query(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 6%. The student should get the remaining 4% if and only if the other column/field is correctly mentioned.
    FROM: The FROM statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the right table is correctly selected in the FROM statement.
    GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth up to 60%):
    SELECT: The SELECT statements are worth up to 30% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "MIN()" and is using the aggregate functions on the right columns/fields then the student should get 30%. Each of the aggregate functions have equal weights.
    GROUP BY: The GROUP BY statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q5
  """
  Outer-Query(Worth up to 30%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 5%. The student should get the remaining 5% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have equal weights.
    JOIN: The JOIN statement is worth up to 10% of the overall grade. The student should get 5% for joining the right table and 5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth 70%):
    SELECT: The SELECT statements are worth up to 40% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "MAX()" and is using the aggregate functions on the right columns/fields then the student should get 40%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statement is worth up to 15% of the overall grade. The student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q6
  """
  Outer-Query(Worth up to 55%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the keyword DISTINCT and is using the keyword on the right column/field then the student should get 5%. The student should get the remaining 5% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have equal weights.
    JOIN: The JOIN statement is worth up to 10% of the overall grade. The student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 30% of the overall grade. Each predicate in the WHERE statement have the same weight.
    ORDER BY: THE ORDER BY statement is worth up to 5%. The student should get 2.5% for ordering by the right column/field. The student should get the remaining 2.5% for ordering by the correct order.
  Inner-Queries(Worth up to 45%):
    SELECT: The SELECT statements are worth up to 5% of the overall grade. The student should get the 5% if and only if the other column/field is correctly mentioned.
    FROM: The FROM statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the right table is correctly selected in the FROM statement.
    WHERE: The WHERE statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the predicate.
  """,
  # Q7
  """
  Outer-Query(Worth up to 30%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. The student should get the 5% if and only if the column/field is correctly mentioned.
    FROM: The FROM statement is worth up to 5% of the overall grade. The student should get the 5% if and only if the right table is correctly selected in the FROM statement.
    WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth up to 70%):
    SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has used the aggregate functions "COUNT()", "DISTINCT", "MAX()" and is using the aggregate functions on the right columns/fields then the student should get 30%. Each of the aggregate functions have equal weights.
    GROUP BY: The GROUP BY statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 20% of the overall grade. If the student's query has used the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 10%. The student should get the remaining 10% if and only if the student correctly wrote the predicate.
  """,
  # Q8
  """
  Outer-Query(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 6% of the overall grade. The student should get the 6% if and only if the correct columns/fields are selected correctly. Each column/field have equal weights.
    JOIN: The JOIN statements are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    ORDER BY: THE ORDER BY statement is worth up to 4%. The student should get 2% for ordering by the right column/field. The student should get the remaining 2% for ordering by the correct order.
  Inner-Queries(There are two expected inner-queries. Each worth up to 30%):
    SELECT: The SELECT statement is worth up to 15% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right columns/fields then the student should get 10%. Each of the aggregate functions have equal weights. The student should get the remaining 5% if and only if the two columns/fields are correctly mentioned. Each column/field is worth 2.5%.
    JOIN: The JOIN statement is worth up to 5% of the overall grade. The student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q9
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 7.5%. The student should get the remaining 2.5% if and only if the other column/field is correctly mentioned.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 15% of the overall grade. Each predicate in the HAVING statement have the same weight.
  Inner-Queries(There are two expected inner-queries. Each worth up to 25%):
    SELECT: The SELECT statement is worth up to 15% of the overall grade. If the student's query has used the aggregate functions "COUNT()", "MAX()" OR "MIN()"(remember if one inner-query uses "MAX()" the other must use "MIN()") and is using the aggregate functions on the right columns/fields then the student should get 15%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 8% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2% for joining the right table and 2% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 2% of the overall grade. The student should get all 2% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q10
  """
  Outer-Query(Worth up to 55%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 5%. The student should get the remaining 5% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct fields. Mentioning each field in the GROUP BY statement have the same weight.
    HAVING: The HAVING statement is worth up to 5% of the overall grade. Each predicate in the HAVING statement have the same weight. The student should get the entire 5% if and only if both the predicates are correct.
    ORDER BY: THE ORDER BY statement is worth up to 5%. The student should get 2.5% for ordering by the right column/field. The student should get the remaining 2.5% for ordering by the correct order.
  Inner-Queries(Worth up to 45%):
    SELECT: The SELECT statements are worth up to 20% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "MAX()" and is using the aggregate functions on the right columns/fields then the student should get 20%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 15% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition(s).
    GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q11
  """
  Outer-Query(Worth up to 20%):
    SELECT: The SELECT statement is worth up to 15% of the overall grade. The student should get the 15% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    FROM: The FROM statement is worth up to 5% of the overall grade. The student should get the 5% if and only if the right table is correctly selected in the FROM statement.
  Inner-Queries(There are two expected inner-queries. Each worth up to 40%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right columns/fields then the student should get 10%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 10% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition(s).
    WHERE: The WHERE statements are worth up to 20% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q12
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "SUM()" and is using the aggregate function on the right column/field then the student should get 5%. The student should get the remaining 5% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
    ORDER BY: THE ORDER BY statement is worth up to 5%. The student should get 2.5% for ordering by the right column/field. The student should get the remaining 2.5% for ordering by the correct order.
  Inner-Queries(Worth up to 50%):
    SELECT: The SELECT statements are worth up to 30% of the overall grade. If the student's query has used the aggregate functions "SUM()" and "AVG()" and is using the aggregate functions on the right columns/fields then the student should get 30%. Each of the aggregate functions have the same weight.
    JOIN: The JOIN statements are worth up to 10% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q13
  """
  Outer-Query(Worth up to 35%):
    SELECT: The SELECT statement is worth up to 20% of the overall grade. If the student's query has mentioned the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 10%. The student should get the remaining 10% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 10% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
  Inner-Query(Worth up to 65%):
    SELECT: The SELECT statements are worth up to 40% of the overall grade. If the student's query has used the aggregate functions "ROUND()"(with the correct rounding),  "AVG()", "COUNT()", and "DISTINCT" and is using the aggregate functions on the right columns/fields then the student should get 40%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statement is worth up to 10% of the overall grade. The student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q14
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 6% of the overall grade. The student should get 6% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 40% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    ORDER BY: THE ORDER BY statement is worth up to 4%. The student should get 2% for ordering by the right column/field. The student should get the remaining 2% for ordering by the correct order.
  Inner-Queries(There are two expected inner-queries. Each worth up to 25%):
    SELECT: The SELECT statement is worth up to 15% of the overall grade. If the student's query has used the aggregate functions "AVG()" and is using the aggregate functions on the right columns/fields then the student should get 12.5%. The student should get the remaining 2.5% if and only if the other column/field is correctly mentioned.
    FROM: The FROM statement is worth up to 2.5% of the overall grade. The student should get the 2.5% if and only if the right table is correctly selected in the FROM statement.
    GROUP BY: The GROUP BY statement is worth up to 2.5% of the overall grade. The student should get all 2.5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
  """
]

RUBRIC_BY_QUESTION_HW3 = [
  # Q1
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has mentioned the keyword "DISTINCT" and is using it on the right columns/fields then the student should get 20%. The student should get the remaining 10% if and only if the correct column/field is mentioned.
  JOIN: The JOIN statements are worth up to 40% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 10% for joining the right table and 10% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the predicate.
  """,
  # Q2
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get 20% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 40% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 10% for joining the right table and 10% for joining the table on the right condition.
  WHERE: The WHERE statements are worth up to 40% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q3
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 60% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
  WHERE: The WHERE statements are worth up to 30% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q4
  """
  SELECT: The SELECT statement is worth up to 15% of the overall grade. If the student's query has mentioned the keyword "DISTINCT" and is using it on the right columns/fields then the student should get 10%. The student should get the remaining 5% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 70% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
  WHERE: The WHERE statements are worth up to 15% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q5
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get 20% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 70% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 17.5% for joining the right table and 17.5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the predicate.
  """,
  # Q6
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 60% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the predicate.
  """,
  # Q7
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 80% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 10% for joining the right table and 10% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  """,
  # Q8
  """
  SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 80% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 10% for joining the right table and 10% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  """,
  # Q9
  """
  SELECT: The SELECT statement is worth up to 80% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get the 80%.
  FROM: The FROM statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the FROM statement exists with the correct table selected.
  """,
  # Q10
  """
  SELECT: The SELECT statement is worth up to 60% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get the 60%.
  FROM: The FROM statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the FROM statement exists with the correct table selected.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the predicate.
  """,
  # Q11
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has mentioned the aggregate functions "ROUND()" and "AVG()" and is using the aggregate functions on the right column/field then the student should get 25%. Each of the aggregate functions have the same weight. The student should get the remaining 5% if and only if the other column/field is correctly mentioned.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the predicate.
  GROUP BY: The GROUP BY statement is worth up to 25% of the overall grade. The student should get all 25% if and only if the GROUP BY statement exists with the correct field.
  HAVING: The HAVING statement is worth up to 25% of the overall grade. The student should get all 25% if and only if the student correctly wrote the predicate.
  """,
  # Q12
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has mentioned the aggregate function "COUNT()" and is using the aggregate function on the right column/field then the student should get 20%. The student should get the remaining 10% if and only if the other column/field is correctly mentioned.
  JOIN: The JOIN statement is worth up to 20% of the overall grade. The student should get 10% for joining the right table and 10% for joining the table on the right condition.
  GROUP BY: The GROUP BY statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the GROUP BY statement exists with the correct field.
  HAVING: The HAVING statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the predicate.
  """,
  # Q13
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get 20% if and only if the columns/fields are correctly mentioned. Each column/field have the same weight in both queries.
  JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement in both queries have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 20% of the overall grade. Each predicate in the WHERE statement have the same weight in both queries.
  UNION: The UNION keyword or any equivalent logic that evaluates to the same result as using UNION is worth up to 40% of the overall grade. If the student mentions UNION inbetween the two queries, give the student the entire 40%.
  """,
  # Q14
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. The student should get 30% if and only if the columns/fields are correctly mentioned. Each column/field have the same weight in both queries.
  JOIN: The JOIN statements are worth up to 40% of the overall grade. Each JOIN statement in both queries have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight in both queries.
  UNION: The UNION keyword or any equivalent logic that evaluates to the same result as using UNION is worth up to 20% of the overall grade. If the student mentions UNION inbetween the two queries, give the student the entire 20%.
  """,
  # Q15
  """
  SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get 20% if and only if the columns/fields are correctly mentioned. Each column/field have the same weight in both queries.
  JOIN: The JOIN statements are worth up to 50% of the overall grade. Each JOIN statement in both queries have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight in both queries.
  INTERSECT: The INTERSECT keyword or any equivalent logic that evaluates to the same result as using INTERSECT is worth up to 20% of the overall grade. If the student mentions INTERSECT inbetween the two queries, give the student the entire 20%.
  """,
]

RUBRIC_BY_QUESTION_HW4 = [
  # Q1
  """
  SELECT: The SELECT statements are worth up to 70% of the overall grade. If the student's query has mentioned the aggregate functions "MAX()" and "MIN()" and is using the aggregate functions on the right columns/fields then the student should get 30%. Each of the aggregate functions have the same weight. The student should get the remaining 40% if and only if the correct column/field is mentioned. Each column/field have the same weight.
  FROM: The FROM statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the FROM statement exists with the correct table selected.
  WHERE: The WHERE statements are worth up to 20% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q2
  """
  Outer-Query(Worth up to 80%):
    SELECT: The SELECT statement is worth up to 20% of the overall grade. If the student's query has mentioned the aggregate functions "ROUND()" and "AVG()" and is using the aggregate functions on the right column/field then the student should get 15%. Each of the aggregate functions have the same weight. The student should get the remaining 5% if and only if the other column/field is correctly mentioned.
    JOIN: The JOIN statements are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth up to 20%):
    SELECT: The SELECT statement is worth up to 15% of the overall grade. If the student's query has used the aggregate functions "AVG()" and is using the aggregate functions on the right columns/fields then the student should get the 15%.
    FROM: The FROM statement is worth up to 5% of the overall grade. The student should get the 5% if and only if the right table is correctly selected in the FROM statement.
  """,
  # Q3
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 20% of the overall grade. If the student's query has mentioned the aggregate functions "AVG()" and "COUNT()" and is using the aggregate functions on the right columns/fields then the student should get 20%. Each of the aggregate functions have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth up to 50%):
    SELECT: The SELECT statements are worth up to 20% of the overall grade. If the student's query has used the aggregate functions "MAX()" and "AVG()" and is using the aggregate functions on the right columns/fields then the student should get 20%. Each of the aggregate functions have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
  """,
  # Q4
  """
  Outer-Query(Worth up to 65%):
    SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get 20% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth up to 35%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the correct column/field is correctly mentioned.
    FROM: The FROM statement is worth up to 5% of the overall grade. The student should get the 5% if and only if the right table is correctly selected in the FROM statement.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
    HAVING: The HAVING statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the student correctly wrote the predicate.
  """,
  # Q5
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 5%. The student should get the remaining 5% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2% for joining the right table and 2% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct fields.
    HAVING: The HAVING statement is worth up to 10% of the overall grade. Each predicate in the HAVING statement have the same weight.
  Inner-Queries(There are two expected inner-queries. Each worth up to 25%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "MAX()" OR "MIN()"(remember if one inner-query uses "MAX()" the other must use "MIN()") and is using the aggregate functions on the right columns/fields then the student should get 10%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 5% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 0.5% for joining the right table and 0.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct field.
  """,
  # Q6
  """
  Outer-Query(Worth up to 60%):
    SELECT: The SELECT statement is worth up to 20% of the overall grade. The student should get the 20% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 20% of the overall grade. Each predicate in the WHERE statement have the same weight.
  Inner-Queries(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has mentioned the aggregate function "AVG()" and is using the aggregate function on the right column/field then the student should get the 10%.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q7
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 10% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 30% of the overall grade. Each predicate in the WHERE statement have the same weight.
  Inner-Queries(There are two expected inner-queries. Each worth up to 25%):
    SELECT: The SELECT statement is worth up to 15% of the overall grade. If the student's query has used the aggregate function "MAX()" or "MIN()"(remember if one inner-query uses "MAX()" the other must use "MIN()") and is using the aggregate function on the right column/field then the student should get the 15%.
    JOIN: The JOIN statement is worth up to 5% of the overall grade. The student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
  """,
  # Q8
  """
  SELECT: The SELECT statement is worth up to 30% of the overall grade. If the student's query has mentioned the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 20%. Each of the aggregate functions have the same weight. The student should get the remaining 10% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  JOIN: The JOIN statements are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
  WHERE: The WHERE statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the student correctly wrote the predicate.
  GROUP BY: The GROUP BY statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the GROUP BY statement exists with the correct columns/fields. Each column/field have the same weight.
  HAVING: The HAVING statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the student correctly wrote the predicate.
  """,
  # Q9
  """
  Outer-Query(Worth up to 70%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 40% of the overall grade. Each predicate in the WHERE statement have the same weight.
  Inner-Queries(Worth up to 30%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the correct column/fields is mentioned.
    JOIN: The JOIN statement is worth up to 15% of the overall grade. The student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  """,
  # Q10
  """
  Outer-Query(Worth up to 20%):
    SELECT: The SELECT statement is worth up to 4% of the overall grade. The student should get the 4% if and only if the correct columns/fields are selected correctly. Each column/field have equal weights.
    FROM: The FROM statement is worth up to 6% of the overall grade. The student should get all 6% if and only if the FROM statement exists with the correct table OR SubQuery selected.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  Inner-Query(In the FROM Statement of the Outer-Query, worth up to 35%):
    SELECT: The SELECT statement is worth up to 13% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 10%. Each of the aggregate functions have equal weights. The student should get the remaining 3% if and only if the two columns/fields are correctly mentioned. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 15% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 7% of the overall grade. The student should get all 7% if and only if the GROUP BY statement exists with the correct columns/fields. Each column/field have the same weight.
  Inner-Query(In the WHERE Statement of the Outer-Query, worth up to 45%):
    SELECT: The SELECT statement is worth up to 17% of the overall grade. If the student's query has used the aggregate functions "MAX()", "COUNT()", and "DISTINCT" and is using the aggregate functions on the right columns/fields then the student should get 15%. Each of the aggregate functions have equal weights. The student should get the remaining 2% if and only if the two columns/fields are correctly mentioned. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 15% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    GROUP BY: The GROUP BY statement is worth up to 3% of the overall grade. The student should get all 3% if and only if the GROUP BY statement exists with the correct columns/fields. Each column/field have the same weight.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  """,
  # Q11
  """
  Outer-Query(Worth up to 28%):
    SELECT: The SELECT statement is worth up to 8% of the overall grade. If the student's query has mentioned the keyword "DISTINCT" and is using it on the right columns/fields then the student should get 5%. The student should get the remaining 3% if and only if the other columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statement is worth up to 5% of the overall grade. The student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 15% of the overall grade. The student should get all 15% if and only if the student correctly wrote the predicate.
  Inner-Query(The first level inner query is worth up to 42%):
    SELECT: The SELECT statement is worth up to 12% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 12%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight.
  Inner-Query(The second level inner query is worth up to 30%):
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q12
  """
  Outer-Query(Worth up to 30%):
    SELECT: The SELECT statement is worth up to 6% of the overall grade. The student should get the 6% if and only if the correct columns/fields are selected correctly. Each column/field have equal weights.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 4% of the overall grade. The student should get all 4% if and only if the student correctly wrote the predicate.
  Inner-Query(In the first COALESCE() Statement of the Outer-Query, worth up to 35%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. If the student's query has used the aggregate functions "ROUND()" and "AVG()" and is using the aggregate functions on the right column/field then the student should get the 5%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct column/field.
  Inner-Query(In the second COALESCE() Statement of the Outer-Query, worth up to 35%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. If the student's query has used the aggregate function "MAX()" and is using the aggregate function on the right column/field then the student should get the 5%.
    JOIN: The JOIN statements are worth up to 20% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 5% for joining the right table and 5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the student correctly wrote the predicate.
    GROUP BY: The GROUP BY statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the GROUP BY statement exists with the correct column/field.
  """,
  # Q13
  """
  Outer-Query(Worth up to 10%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
  Inner-Queries(There are two expected inner-queries. Each worth up to 45%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 10%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statements are worth up to 25% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
  # Q14
  """
  Outer-Query(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    JOIN: The JOIN statements are worth up to 30% of the overall grade. Each JOIN statement have the same weight. For each JOIN statement the student should get 7.5% for joining the right table and 7.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. The student should get all 10% if and only if the student correctly wrote the predicate.
  Inner-Queries(Worth up to 50%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. The student should get all 5% if and only if the correct column/fields is mentioned.
    GROUP BY: The GROUP BY statement is worth up to 20% of the overall grade. The student should get all 20% if and only if the GROUP BY statement exists with the correct column/field.
    HAVING: The HAVING statement is worth up to 25% of the overall grade. The student should get all 25% if and only if the student correctly wrote the predicate.
  """,
  # Q15
  """
  Outer-Query(Worth up to 40%):
    SELECT: The SELECT statement is worth up to 10% of the overall grade. The student should get the 10% if and only if the columns/fields are correctly mentioned in the right order. Each column/field have the same weight.
    WHERE: The WHERE statement is worth up to 30% of the overall grade. The student should get all 30% if and only if the student correctly wrote the predicate.
  Inner-Queries(There are three expected inner-queries. Each worth up to 20%):
    SELECT: The SELECT statement is worth up to 5% of the overall grade. If the student's query has used the aggregate functions "COUNT()" and "DISTINCT" and is using the aggregate functions on the right column/field then the student should get 5%. Each of the aggregate functions have equal weights.
    JOIN: The JOIN statement is worth up to 5% of the overall grade. The student should get 2.5% for joining the right table and 2.5% for joining the table on the right condition.
    WHERE: The WHERE statement is worth up to 10% of the overall grade. Each predicate in the WHERE statement have the same weight.
  """,
]

LOGIC_BASED_RUBRIC = """8-Level Change Magnitude Scale (Query-Agnostic)

Note: Remember if you have a mix of multiple different level edits, the overall grade moves 1 level down. For example, if you have a level 1 and level 2 edit/error, then the grade moves down to level 3, this is what "Mix of multiple Level 1 or Level 2 errors." imples.

Level 0 — No Change Needed (100%):
 - Student query is already fully correct.
 - Only whitespace or formatting differences.

Level 1 — Trivial Cosmetic Changes (95-100%):
 - Only reordering columns or removing extra columns in the SELECT statement.
 - Minor formatting changes or typos that do not affect logic.
 - Logical structure untouched.

Level 2 — Minor Fixes (80-95%):
 - Multiple Level 1 errors.
 - Unnecessary use of predicate in WHERE/HAVING statements (e.g., redundant conditions).
 - Unecessary join that do not affect final result.
 - Unecessary use of subquery that do not affect final result.
 - Predicate uses "=" instead of "like" or vice-versa in WHERE/HAVING statements.
 - No change to logic, joins, or predicates.

Level 3 — Minor Logical Issues (65-80%):
 - Mix of multiple Level 1 or Level 2 errors.
 - Incorrect Logical Operator that connects predicates in WHERE/HAVING statements (e.g., AND instead of OR).
 - Incorrect comparison Operators in predicates in WHERE/HAVING statements (e.g., > instead of >=).
 - Incorrect or Missing Aggregate Functions.
 - Missing DISTINCT.
 - Incorrect JOIN condition for required JOIN statements.
 - Structure still mostly correct.

Level 4 — Moderate Structural Corrections (50-65%):
 - Mix of multiple Level 1, Level 2, or Level 3 errors.
 - Missing predicates in WHERE/HAVING statements.
 - Missing JOIN statements or incorrect JOIN Types.
 - Missing GROUP BY or Order BY Statement.
 - Missing Required Set Operator.

Level 5 — Significant Structural Rewrite (35-50%):
 - Mix of multiple Level 1, Level 2, Level 3, or level 4 errors.
 - Missing entire sub queries when needed.
 - Major Fix but still build on student's logic.

Level 6 — Major Rewrite (20-35%):
 - Mix of multiple Level 1, Level 2, Level 3, level 4, or level 5 errors.
 - Student's query contained severe conceptual misunderstandings.
 - Major Fixes and rewrites are needed.
 - Edits rebuilt most of the query to produce correctness.

Level 7 — Almost Completely Wrong (5-20%):
 - Mix of multiple Level 1, Level 2, Level 3, level 4, level 5, or level 6 errors.
 - Edits had to rebuild the entire query.
 - Query does not correspond to the required SQL logic at all.
 - Only shares the right table names or similar keywords.

Level 8 — Nonsensical or Irrelevant Query (0-5%):
 - Mix of multiple Level 1, Level 2, Level 3, level 4, level 5, level 6, or level 7 errors.
 - Query is syntactically meaningless or semantically unrelated."""
