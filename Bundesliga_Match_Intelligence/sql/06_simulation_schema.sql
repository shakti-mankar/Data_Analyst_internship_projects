
USE bundesliga_intelligence;

CREATE TABLE IF NOT EXISTS sim_results (
    league_shortcut VARCHAR(10) NOT NULL,
    season_start_year SMALLINT NOT NULL,
    as_of_matchday SMALLINT NOT NULL,
    team_id INT NOT NULL,

    expected_points DECIMAL(5,1) NOT NULL,
    p_title DECIMAL(5,4) NOT NULL,
    p_top4 DECIMAL(5,4) NOT NULL,
    p_relegation DECIMAL(5,4) NOT NULL,

    n_sims INT NOT NULL,
    run_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (
        league_shortcut,
        season_start_year,
        as_of_matchday,
        team_id
    ),

    FOREIGN KEY (team_id)
        REFERENCES dim_team(team_id),

    CHECK (expected_points >= 0),
    CHECK (p_title BETWEEN 0 AND 1),
    CHECK (p_top4 BETWEEN 0 AND 1),
    CHECK (p_relegation BETWEEN 0 AND 1),
    CHECK (n_sims > 0)
);


DESCRIBE sim_results;

SELECT
    COUNT(*) AS teams_simulated,
    MIN(n_sims) AS minimum_simulations,
    MAX(n_sims) AS maximum_simulations
FROM sim_results
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2024
  AND as_of_matchday = 20;
  
  
  
  
  SELECT
    SUM(p_title) AS total_title_probability
FROM sim_results
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2024
  AND as_of_matchday = 20;
  
  
  
  
  SELECT
    SUM(p_top4) AS total_top4_probability,
    SUM(p_relegation) AS total_relegation_probability
FROM sim_results
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2024
  AND as_of_matchday = 20;
  
  
  
  SELECT
    dt.team_name,
    sr.expected_points,
    sr.p_title,
    sr.p_top4,
    sr.p_relegation
FROM sim_results sr
JOIN dim_team dt
    ON sr.team_id = dt.team_id
WHERE sr.league_shortcut = 'bl1'
  AND sr.season_start_year = 2024
  AND sr.as_of_matchday = 20
ORDER BY sr.p_title DESC;




SELECT
    dt.team_name,
    sr.expected_points,
    sr.p_title,
    sr.p_top4,
    sr.p_relegation,
    sr.n_sims
FROM sim_results sr
JOIN dim_team dt
    ON sr.team_id = dt.team_id
WHERE sr.league_shortcut = 'bl1'
  AND sr.season_start_year = 2024
  AND sr.as_of_matchday = 20
ORDER BY sr.expected_points DESC;




SELECT
    matchday,
    COUNT(*) AS total_matches,
    SUM(
        CASE
            WHEN home_goals_ft IS NOT NULL
             AND away_goals_ft IS NOT NULL
            THEN 1 ELSE 0
        END
    ) AS completed_matches,
    SUM(
        CASE
            WHEN home_goals_ft IS NULL
              OR away_goals_ft IS NULL
            THEN 1 ELSE 0
        END
    ) AS unfinished_matches
FROM fact_match
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2024
GROUP BY matchday
ORDER BY matchday;



SELECT
    COUNT(*) AS total_matches,
    SUM(
        CASE
            WHEN home_goals_ft IS NOT NULL
             AND away_goals_ft IS NOT NULL
            THEN 1 ELSE 0
        END
    ) AS completed_matches,
    SUM(
        CASE
            WHEN home_goals_ft IS NULL
              OR away_goals_ft IS NULL
            THEN 1 ELSE 0
        END
    ) AS unfinished_matches,
    MIN(matchday) AS first_matchday,
    MAX(matchday) AS last_matchday
FROM fact_match
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2024;
  
  
  
  
  
  
  
SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS total_matches,
    SUM(
        CASE
            WHEN home_goals_ft IS NOT NULL
             AND away_goals_ft IS NOT NULL
            THEN 1 ELSE 0
        END
    ) AS completed_matches,
    SUM(
        CASE
            WHEN home_goals_ft IS NULL
              OR away_goals_ft IS NULL
            THEN 1 ELSE 0
        END
    ) AS unfinished_matches
FROM fact_match
GROUP BY league_shortcut, season_start_year
HAVING unfinished_matches > 0
ORDER BY season_start_year DESC;




-- ####################################################### ETL


USE bundesliga_intelligence;

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    pipeline_name VARCHAR(100) NOT NULL,

    run_type VARCHAR(30) NOT NULL,

    started_at DATETIME NOT NULL,

    completed_at DATETIME NULL,

    status VARCHAR(20) NOT NULL,

    records_extracted INT DEFAULT 0,

    records_transformed INT DEFAULT 0,

    records_loaded INT DEFAULT 0,

    error_message TEXT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



DESCRIBE etl_run_log;


SELECT *
FROM etl_run_log
ORDER BY run_id DESC
LIMIT 5;


SELECT
    run_id,
    pipeline_name,
    run_type,
    started_at,
    completed_at,
    status,
    error_message
FROM etl_run_log
ORDER BY run_id DESC
LIMIT 5; 