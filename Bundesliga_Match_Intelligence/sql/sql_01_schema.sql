
CREATE DATABASE bundesliga_intelligence;

USE bundesliga_intelligence;

-- ==========================================
-- 1. DIM_LEAGUE
-- ==========================================

CREATE TABLE IF NOT EXISTS dim_league (

    league_shortcut VARCHAR(10) PRIMARY KEY,

    league_name VARCHAR(100) NOT NULL,

    tier SMALLINT NOT NULL,

    CONSTRAINT chk_league_tier
        CHECK (tier IN (1, 2)

    )

);


-- ==========================================
-- 2. DIM_TEAM
-- ==========================================

CREATE TABLE IF NOT EXISTS dim_team (

    team_id INT PRIMARY KEY,

    team_name VARCHAR(100) NOT NULL,

    short_name VARCHAR(50),

    icon_url VARCHAR(300)

);


-- ==========================================
-- 3. DIM_VENUE
-- ==========================================

CREATE TABLE IF NOT EXISTS dim_venue (

    venue_id INT PRIMARY KEY,

    city VARCHAR(100),

    stadium VARCHAR(150)

);


-- ==========================================
-- 4. FACT_MATCH
-- ==========================================

CREATE TABLE IF NOT EXISTS fact_match (

    match_id INT PRIMARY KEY,

    league_shortcut VARCHAR(10) NOT NULL,

    season_start_year SMALLINT NOT NULL,

    matchday SMALLINT NOT NULL,

    kickoff_utc DATETIME NOT NULL,

    home_team_id INT NOT NULL,

    away_team_id INT NOT NULL,

    home_goals_ht SMALLINT,

    away_goals_ht SMALLINT,

    home_goals_ft SMALLINT,

    away_goals_ft SMALLINT,

    is_finished BOOLEAN NOT NULL DEFAULT FALSE,

    attendance INT,

    venue_id INT,

    last_update_utc DATETIME,

    CONSTRAINT fk_match_league
        FOREIGN KEY (league_shortcut)
        REFERENCES dim_league(league_shortcut),

    CONSTRAINT fk_match_home_team
        FOREIGN KEY (home_team_id)
        REFERENCES dim_team(team_id),

    CONSTRAINT fk_match_away_team
        FOREIGN KEY (away_team_id)
        REFERENCES dim_team(team_id),

    CONSTRAINT fk_match_venue
        FOREIGN KEY (venue_id)
        REFERENCES dim_venue(venue_id),

    CONSTRAINT chk_different_teams
        CHECK (home_team_id <> away_team_id),

    CONSTRAINT chk_matchday
        CHECK (matchday BETWEEN 1 AND 34),

    CONSTRAINT chk_home_goals
        CHECK (home_goals_ft IS NULL OR home_goals_ft >= 0),

    CONSTRAINT chk_away_goals
        CHECK (away_goals_ft IS NULL OR away_goals_ft >= 0),

    CONSTRAINT uq_match_teams
        UNIQUE (
            league_shortcut,
            season_start_year,
            home_team_id,
            away_team_id
        )

);


-- ==========================================
-- 5. FACT_GOAL
-- ==========================================

CREATE TABLE IF NOT EXISTS fact_goal (

    goal_id INT PRIMARY KEY,

    match_id INT NOT NULL,

    minute SMALLINT,

    scorer_id INT,

    scorer_name VARCHAR(100),

    score_home_after SMALLINT NOT NULL,

    score_away_after SMALLINT NOT NULL,

    is_penalty BOOLEAN NOT NULL DEFAULT FALSE,

    is_own_goal BOOLEAN NOT NULL DEFAULT FALSE,

    is_overtime BOOLEAN NOT NULL DEFAULT FALSE,

    CONSTRAINT fk_goal_match
        FOREIGN KEY (match_id)
        REFERENCES fact_match(match_id),

    CONSTRAINT chk_goal_minute
        CHECK (minute IS NULL OR minute >= 0),

    CONSTRAINT chk_goal_score_home
        CHECK (score_home_after >= 0),

    CONSTRAINT chk_goal_score_away
        CHECK (score_away_after >= 0)

);


-- ==========================================
-- 6. TABLE_VALIDATION
-- ==========================================

CREATE TABLE IF NOT EXISTS table_validation (

    league_shortcut VARCHAR(10) NOT NULL,

    season_start_year SMALLINT NOT NULL,

    team_id INT NOT NULL,

    official_points INT NOT NULL,

    computed_points INT NOT NULL,

    points_diff INT NOT NULL,

    PRIMARY KEY (
        league_shortcut,
        season_start_year,
        team_id
    ),

    CONSTRAINT fk_validation_league
        FOREIGN KEY (league_shortcut)
        REFERENCES dim_league(league_shortcut),

    CONSTRAINT fk_validation_team
        FOREIGN KEY (team_id)
        REFERENCES dim_team(team_id)

);


-- ==========================================
-- DATABASE CREATION COMPLETED
-- ==========================================

SHOW TABLES;




INSERT INTO dim_league
(league_shortcut, league_name, tier)
VALUES
('bl1', 'Bundesliga 1', 1),
('bl2', 'Bundesliga 2', 2);

SELECT * FROM dim_league;


--  Verifying all six tables
DESCRIBE dim_league;
DESCRIBE dim_team;
DESCRIBE dim_venue;
DESCRIBE fact_match;
DESCRIBE fact_goal;
DESCRIBE table_validation;


SELECT DATABASE();

SHOW TABLES;

USE bundesliga_intelligence;

SELECT
    match_id,
    matchday,
    home_team_id,
    away_team_id,
    home_goals_ft,
    away_goals_ft,
    is_finished
FROM fact_match
LIMIT 10;


SELECT
    goal_id,
    match_id,
    minute,
    scorer_name,
    score_home_after,
    score_away_after,
    is_penalty,
    is_own_goal
FROM fact_goal
LIMIT 10;


SELECT COUNT(*) AS total_goals
FROM fact_goal;

