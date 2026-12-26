
USE bundesliga_intelligence;

-- ==========================================
-- 1. COMPLETE LEAGUE TABLE FOR EVERY SEASON
-- ==========================================

WITH team_matches AS (

    -- Home team statistics
    SELECT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id,

        1 AS played,

        CASE
            WHEN home_goals_ft > away_goals_ft THEN 1
            ELSE 0
        END AS wins,

        CASE
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS draws,

        CASE
            WHEN home_goals_ft < away_goals_ft THEN 1
            ELSE 0
        END AS losses,

        home_goals_ft AS goals_for,
        away_goals_ft AS goals_against

    FROM fact_match
    WHERE is_finished = TRUE

    UNION ALL

    -- Away team statistics
    SELECT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id,

        1 AS played,

        CASE
            WHEN away_goals_ft > home_goals_ft THEN 1
            ELSE 0
        END AS wins,

        CASE
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END AS draws,

        CASE
            WHEN away_goals_ft < home_goals_ft THEN 1
            ELSE 0
        END AS losses,

        away_goals_ft AS goals_for,
        home_goals_ft AS goals_against

    FROM fact_match
    WHERE is_finished = TRUE
),

team_summary AS (

    SELECT
        league_shortcut,
        season_start_year,
        team_id,

        SUM(played) AS played,
        SUM(wins) AS wins,
        SUM(draws) AS draws,
        SUM(losses) AS losses,

        SUM(goals_for) AS goals_for,
        SUM(goals_against) AS goals_against,

        SUM(goals_for) - SUM(goals_against)
            AS goal_difference,

        SUM(wins) * 3 + SUM(draws)
            AS points

    FROM team_matches

    GROUP BY
        league_shortcut,
        season_start_year,
        team_id
),

ranked_table AS (

    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY league_shortcut, season_start_year
            ORDER BY
                points DESC,
                goal_difference DESC,
                goals_for DESC,
                team_id
        ) AS position

    FROM team_summary
)

SELECT
    r.league_shortcut,
    r.season_start_year,
    r.position,
    t.team_name,

    r.played,
    r.wins,
    r.draws,
    r.losses,

    r.goals_for,
    r.goals_against,
    r.goal_difference,
    r.points

FROM ranked_table r

JOIN dim_team t
    ON r.team_id = t.team_id

ORDER BY
    r.league_shortcut,
    r.season_start_year,
    r.position;


-- ==========================================
-- 2. SEASON CHAMPIONS
-- ==========================================

WITH team_matches AS (

    SELECT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id,

        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points,

        home_goals_ft AS goals_for,
        away_goals_ft AS goals_against

    FROM fact_match
    WHERE is_finished = TRUE

    UNION ALL

    SELECT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id,

        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END AS points,

        away_goals_ft AS goals_for,
        home_goals_ft AS goals_against

    FROM fact_match
    WHERE is_finished = TRUE
),

team_summary AS (

    SELECT
        league_shortcut,
        season_start_year,
        team_id,

        SUM(points) AS points,
        SUM(goals_for) - SUM(goals_against)
            AS goal_difference,
        SUM(goals_for) AS goals_for

    FROM team_matches

    GROUP BY
        league_shortcut,
        season_start_year,
        team_id
),

champions AS (

    SELECT
        *,

        ROW_NUMBER() OVER (
            PARTITION BY league_shortcut, season_start_year
            ORDER BY
                points DESC,
                goal_difference DESC,
                goals_for DESC,
                team_id
        ) AS position

    FROM team_summary
)

SELECT
    c.league_shortcut,
    c.season_start_year,
    t.team_name AS champion,
    c.points,
    c.goal_difference,
    c.goals_for

FROM champions c

JOIN dim_team t
    ON c.team_id = t.team_id

WHERE c.position = 1

ORDER BY
    c.league_shortcut,
    c.season_start_year;


-- ==========================================
-- 3. CHECK NUMBER OF TEAMS PER SEASON
-- ==========================================

SELECT
    league_shortcut,
    season_start_year,
    COUNT(DISTINCT home_team_id) AS home_teams,
    COUNT(DISTINCT away_team_id) AS away_teams

FROM fact_match

GROUP BY
    league_shortcut,
    season_start_year

ORDER BY
    season_start_year,
    league_shortcut;


-- ==========================================
-- 4. CHECK COMPLETED MATCHES PER SEASON
-- ==========================================

SELECT
    league_shortcut,
    season_start_year,

    COUNT(*) AS completed_matches

FROM fact_match

WHERE is_finished = TRUE

GROUP BY
    league_shortcut,
    season_start_year

ORDER BY
    season_start_year,
    league_shortcut;
    
    
    
show tables;

SHOW TABLES LIKE '%standing%';
SHOW TABLES LIKE '%season%';
SHOW TABLES LIKE '%table%';




DESCRIBE fact_match;
DESCRIBE dim_team;

