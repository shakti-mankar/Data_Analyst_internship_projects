
-- =====================================================
-- 08_ADVANCED_TEAM_ANALYTICS.SQL
-- Advanced Bundesliga Team Analytics
-- =====================================================


-- 1. Highest Elo-rated teams

SELECT
    dt.team_name,
    er.rating_after AS highest_elo_rating,
    fm.league_shortcut,
    fm.season_start_year,
    fm.kickoff_utc

FROM elo_rating AS er

JOIN dim_team AS dt
    ON dt.team_id = er.team_id

JOIN fact_match AS fm
    ON fm.match_id = er.match_id

ORDER BY
    er.rating_after DESC

LIMIT 20;


-- 2. Team rolling form: last five matches
-- W = Win, D = Draw, L = Loss

WITH team_matches AS (

    SELECT
        fm.match_id,
        fm.kickoff_utc,
        fm.season_start_year,
        fm.league_shortcut,
        fm.home_team_id AS team_id,

        CASE
            WHEN fm.home_goals_ft > fm.away_goals_ft
                THEN 'W'
            WHEN fm.home_goals_ft = fm.away_goals_ft
                THEN 'D'
            ELSE 'L'
        END AS result,

        CASE
            WHEN fm.home_goals_ft > fm.away_goals_ft
                THEN 3
            WHEN fm.home_goals_ft = fm.away_goals_ft
                THEN 1
            ELSE 0
        END AS points

    FROM fact_match AS fm

    WHERE fm.is_finished = 1
      AND fm.home_goals_ft IS NOT NULL
      AND fm.away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        fm.match_id,
        fm.kickoff_utc,
        fm.season_start_year,
        fm.league_shortcut,
        fm.away_team_id AS team_id,

        CASE
            WHEN fm.away_goals_ft > fm.home_goals_ft
                THEN 'W'
            WHEN fm.away_goals_ft = fm.home_goals_ft
                THEN 'D'
            ELSE 'L'
        END AS result,

        CASE
            WHEN fm.away_goals_ft > fm.home_goals_ft
                THEN 3
            WHEN fm.away_goals_ft = fm.home_goals_ft
                THEN 1
            ELSE 0
        END AS points

    FROM fact_match AS fm

    WHERE fm.is_finished = 1
      AND fm.home_goals_ft IS NOT NULL
      AND fm.away_goals_ft IS NOT NULL
),

rolling_form AS (

    SELECT
        team_id,
        match_id,
        kickoff_utc,
        season_start_year,
        league_shortcut,
        result,

        SUM(points) OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc, match_id
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) AS last_five_points,

        COUNT(*) OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc, match_id
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) AS matches_in_window

    FROM team_matches
)

SELECT
    dt.team_name,
    rf.league_shortcut,
    rf.season_start_year,
    rf.kickoff_utc,
    rf.result AS latest_result,
    rf.matches_in_window,
    rf.last_five_points

FROM rolling_form AS rf

JOIN dim_team AS dt
    ON dt.team_id = rf.team_id

WHERE rf.matches_in_window = 5

ORDER BY
    rf.kickoff_utc DESC,
    dt.team_name;


-- 3. Teams promoted from Bundesliga 2 to Bundesliga 1


-- 3. Teams promoted from Bundesliga 2 to Bundesliga 1

SELECT DISTINCT
    lower_teams.team_id,
    dt.team_name,

    lower_teams.season_start_year
        AS previous_bl2_season,

    upper_teams.season_start_year
        AS promoted_bl1_season

FROM (

    SELECT
        home_team_id AS team_id,
        season_start_year

    FROM fact_match

    WHERE league_shortcut = 'bl2'

    UNION

    SELECT
        away_team_id AS team_id,
        season_start_year

    FROM fact_match

    WHERE league_shortcut = 'bl2'

) AS lower_teams

JOIN dim_team AS dt
    ON dt.team_id = lower_teams.team_id

JOIN (

    SELECT
        home_team_id AS team_id,
        season_start_year

    FROM fact_match

    WHERE league_shortcut = 'bl1'

    UNION

    SELECT
        away_team_id AS team_id,
        season_start_year

    FROM fact_match

    WHERE league_shortcut = 'bl1'

) AS upper_teams

    ON upper_teams.team_id = lower_teams.team_id

   AND upper_teams.season_start_year =
       lower_teams.season_start_year + 1

ORDER BY
    promoted_bl1_season,
    dt.team_name;



-- 4. Longest unbeaten runs by team
-- An unbeaten result is a win or draw.

WITH team_results AS (

    SELECT
        fm.match_id,
        fm.kickoff_utc,
        fm.home_team_id AS team_id,

        CASE
            WHEN fm.home_goals_ft >= fm.away_goals_ft
                THEN 1
            ELSE 0
        END AS unbeaten

    FROM fact_match AS fm

    WHERE fm.is_finished = 1
      AND fm.home_goals_ft IS NOT NULL
      AND fm.away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        fm.match_id,
        fm.kickoff_utc,
        fm.away_team_id AS team_id,

        CASE
            WHEN fm.away_goals_ft >= fm.home_goals_ft
                THEN 1
            ELSE 0
        END AS unbeaten

    FROM fact_match AS fm

    WHERE fm.is_finished = 1
      AND fm.home_goals_ft IS NOT NULL
      AND fm.away_goals_ft IS NOT NULL
),

streak_groups AS (

    SELECT
        team_id,
        match_id,
        kickoff_utc,
        unbeaten,

        SUM(
            CASE WHEN unbeaten = 0 THEN 1 ELSE 0 END
        ) OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc, match_id
        ) AS streak_group

    FROM team_results
),

streak_lengths AS (

    SELECT
        team_id,
        streak_group,
        COUNT(*) AS unbeaten_matches,
        MIN(kickoff_utc) AS streak_start,
        MAX(kickoff_utc) AS streak_end

    FROM streak_groups

    WHERE unbeaten = 1

    GROUP BY
        team_id,
        streak_group
)

SELECT
    dt.team_name,
    sl.unbeaten_matches,
    sl.streak_start,
    sl.streak_end

FROM streak_lengths AS sl

JOIN dim_team AS dt
    ON dt.team_id = sl.team_id

ORDER BY
    sl.unbeaten_matches DESC

LIMIT 20;


-- 5. Team win percentage across all seasons

WITH team_results AS (

    SELECT
        home_team_id AS team_id,

        CASE
            WHEN home_goals_ft > away_goals_ft THEN 1
            ELSE 0
        END AS won

    FROM fact_match

    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        away_team_id AS team_id,

        CASE
            WHEN away_goals_ft > home_goals_ft THEN 1
            ELSE 0
        END AS won

    FROM fact_match

    WHERE is_finished = 1
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL
)

SELECT
    dt.team_name,
    COUNT(*) AS total_matches,
    SUM(tr.won) AS total_wins,

    ROUND(
        100.0 * SUM(tr.won) / COUNT(*), 2
    ) AS win_percentage

FROM team_results AS tr

JOIN dim_team AS dt
    ON dt.team_id = tr.team_id

GROUP BY
    tr.team_id,
    dt.team_name

HAVING COUNT(*) >= 20

ORDER BY
    win_percentage DESC,
    total_wins DESC

LIMIT 20;



DESCRIBE sim_results;