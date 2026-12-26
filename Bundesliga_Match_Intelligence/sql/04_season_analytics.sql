
USE bundesliga_intelligence;

-- ==========================================
-- 1. SEASON-WISE MATCH SUMMARY
-- ==========================================

SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS total_matches,
    SUM(is_finished = TRUE) AS completed_matches,
    SUM(is_finished = FALSE) AS unfinished_matches
FROM fact_match
GROUP BY league_shortcut, season_start_year
ORDER BY season_start_year, league_shortcut;


-- ==========================================
-- 2. HOME WINS, AWAY WINS AND DRAWS
-- ==========================================

SELECT
    league_shortcut,
    season_start_year,

    SUM(home_goals_ft > away_goals_ft) AS home_wins,

    SUM(home_goals_ft < away_goals_ft) AS away_wins,

    SUM(home_goals_ft = away_goals_ft) AS draws,

    COUNT(*) AS total_matches

FROM fact_match
WHERE is_finished = TRUE
GROUP BY league_shortcut, season_start_year
ORDER BY season_start_year, league_shortcut;


-- ==========================================
-- 3. HOME, AWAY AND DRAW PERCENTAGES
-- ==========================================

SELECT
    league_shortcut,

    COUNT(*) AS total_matches,

    ROUND(
        100.0 * SUM(home_goals_ft > away_goals_ft)
        / COUNT(*), 2
    ) AS home_win_percentage,

    ROUND(
        100.0 * SUM(home_goals_ft < away_goals_ft)
        / COUNT(*), 2
    ) AS away_win_percentage,

    ROUND(
        100.0 * SUM(home_goals_ft = away_goals_ft)
        / COUNT(*), 2
    ) AS draw_percentage

FROM fact_match
WHERE is_finished = TRUE
GROUP BY league_shortcut;


-- ==========================================
-- 4. AVERAGE GOALS PER MATCH
-- ==========================================

SELECT
    league_shortcut,
    season_start_year,

    COUNT(*) AS total_matches,

    SUM(home_goals_ft + away_goals_ft) AS total_goals,

    ROUND(
        AVG(home_goals_ft + away_goals_ft), 2
    ) AS average_goals_per_match

FROM fact_match
WHERE is_finished = TRUE
GROUP BY league_shortcut, season_start_year
ORDER BY season_start_year, league_shortcut;


-- ==========================================
-- 5. TOP 10 HIGHEST-SCORING TEAMS
-- ==========================================

SELECT
    t.team_name,

    SUM(
        CASE
            WHEN m.home_team_id = t.team_id
            THEN m.home_goals_ft
            ELSE m.away_goals_ft
        END
    ) AS goals_scored

FROM fact_match m

JOIN dim_team t
    ON t.team_id = m.home_team_id
    OR t.team_id = m.away_team_id

WHERE m.is_finished = TRUE

GROUP BY t.team_id, t.team_name

ORDER BY goals_scored DESC
LIMIT 10;


-- ==========================================
-- 6. BIGGEST MATCH VICTORIES
-- ==========================================

SELECT
    m.match_id,
    m.league_shortcut,
    m.season_start_year,

    home.team_name AS home_team,
    away.team_name AS away_team,

    m.home_goals_ft,
    m.away_goals_ft,

    ABS(m.home_goals_ft - m.away_goals_ft)
        AS goal_difference

FROM fact_match m

JOIN dim_team home
    ON m.home_team_id = home.team_id

JOIN dim_team away
    ON m.away_team_id = away.team_id

WHERE m.is_finished = TRUE

ORDER BY goal_difference DESC
LIMIT 10;


-- ==========================================
-- 7. TOTAL GOALS BY SEASON
-- ==========================================

SELECT
    league_shortcut,
    season_start_year,

    SUM(home_goals_ft + away_goals_ft)
        AS total_goals

FROM fact_match

WHERE is_finished = TRUE

GROUP BY league_shortcut, season_start_year

ORDER BY season_start_year, league_shortcut;


-- ==========================================
-- 8. MATCHES WITH MOST GOALS
-- ==========================================

SELECT
    m.match_id,
    m.league_shortcut,
    m.season_start_year,

    home.team_name AS home_team,
    away.team_name AS away_team,

    m.home_goals_ft,
    m.away_goals_ft,

    (m.home_goals_ft + m.away_goals_ft)
        AS total_goals

FROM fact_match m

JOIN dim_team home
    ON m.home_team_id = home.team_id

JOIN dim_team away
    ON m.away_team_id = away.team_id

WHERE m.is_finished = TRUE

ORDER BY total_goals DESC
LIMIT 10;


-- ==========================================
-- 9. TEAM HOME PERFORMANCE
-- ==========================================

SELECT
    t.team_name,

    COUNT(*) AS home_matches,

    SUM(m.home_goals_ft > m.away_goals_ft)
        AS home_wins,

    SUM(m.home_goals_ft = m.away_goals_ft)
        AS home_draws,

    SUM(m.home_goals_ft < m.away_goals_ft)
        AS home_losses,

    SUM(m.home_goals_ft) AS home_goals_scored

FROM fact_match m

JOIN dim_team t
    ON m.home_team_id = t.team_id

WHERE m.is_finished = TRUE

GROUP BY t.team_id, t.team_name

ORDER BY home_wins DESC;


-- ==========================================
-- 10. TEAM AWAY PERFORMANCE
-- ==========================================

SELECT
    t.team_name,

    COUNT(*) AS away_matches,

    SUM(m.away_goals_ft > m.home_goals_ft)
        AS away_wins,

    SUM(m.away_goals_ft = m.home_goals_ft)
        AS away_draws,

    SUM(m.away_goals_ft < m.home_goals_ft)
        AS away_losses,

    SUM(m.away_goals_ft) AS away_goals_scored

FROM fact_match m

JOIN dim_team t
    ON m.away_team_id = t.team_id

WHERE m.is_finished = TRUE

GROUP BY t.team_id, t.team_name

ORDER BY away_wins DESC;
