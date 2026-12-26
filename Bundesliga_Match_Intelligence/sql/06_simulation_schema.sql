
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
