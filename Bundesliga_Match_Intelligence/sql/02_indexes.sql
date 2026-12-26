
USE bundesliga_intelligence;

-- ======================================
-- 1. FACT_MATCH INDEXES
-- ======================================

-- Search matches by season and league
CREATE INDEX idx_match_season
ON fact_match (league_shortcut, season_start_year);

-- Search matches by matchday
CREATE INDEX idx_match_matchday
ON fact_match (matchday);

-- Search matches by kickoff date
CREATE INDEX idx_match_kickoff
ON fact_match (kickoff_utc);

-- Search matches by home team
CREATE INDEX idx_match_home_team
ON fact_match (home_team_id);

-- Search matches by away team
CREATE INDEX idx_match_away_team
ON fact_match (away_team_id);


-- ======================================
-- 2. FACT_GOAL INDEXES
-- ======================================

-- Find goals belonging to a particular match
CREATE INDEX idx_goal_match
ON fact_goal (match_id);

-- Find goals by scorer
CREATE INDEX idx_goal_scorer
ON fact_goal (scorer_id);


-- ======================================
-- 3. TABLE_VALIDATION INDEX
-- ======================================

CREATE INDEX idx_validation_team
ON table_validation (team_id);


-- ======================================
-- VERIFY INDEXES
-- ======================================

SHOW INDEX FROM fact_match;

SHOW INDEX FROM fact_goal;

SHOW INDEX FROM table_validation;






-- Verifying tables relationships 

SELECT
    TABLE_NAME,
    COLUMN_NAME,
    CONSTRAINT_NAME,
    REFERENCED_TABLE_NAME,
    REFERENCED_COLUMN_NAME

FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE

WHERE TABLE_SCHEMA = 'bundesliga_intelligence'
AND REFERENCED_TABLE_NAME IS NOT NULL

ORDER BY TABLE_NAME;


SELECT
    m.match_id,
    t.team_name AS home_team,
    m.home_goals_ft

FROM fact_match m

JOIN dim_team t
    ON m.home_team_id = t.team_id;
    
    
    
    
    


SHOW TABLES;

SELECT * FROM dim_league;

SELECT COUNT(*) AS total_teams
FROM dim_team;

SELECT COUNT(*) AS total_matches
FROM fact_match;

SELECT COUNT(*) AS total_goals
FROM fact_goal;
