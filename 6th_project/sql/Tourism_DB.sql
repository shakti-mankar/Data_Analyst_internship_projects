CREATE DATABASE tourism_analytics;

USE tourism_analytics;

SELECT *
FROM tourism_master
LIMIT 10;

SELECT COUNT(*) AS total_records
FROM tourism_master;

DESCRIBE tourism_master;


SELECT
    TransactionId,
    COUNT(*) AS duplicate_count
FROM tourism_master
GROUP BY TransactionId
HAVING COUNT(*) > 1;




USE tourism_analytics;

-- =====================================================
-- QUESTION 1: Find the total number of tourism visits.
-- =====================================================

SELECT
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master;


-- =====================================================
-- QUESTION 2: Find the total number of unique tourists.
-- =====================================================

SELECT
    COUNT(DISTINCT UserId) AS Total_Tourists
FROM tourism_master;


-- =====================================================
-- QUESTION 3: Find the total number of unique attractions.
-- =====================================================

SELECT
    COUNT(DISTINCT AttractionId) AS Total_Attractions
FROM tourism_master;


-- =====================================================
-- QUESTION 4: Calculate the average rating given by tourists.
-- =====================================================

SELECT
    ROUND(AVG(Rating), 2) AS Average_Rating
FROM tourism_master;


-- =====================================================
-- QUESTION 5: Find the top 10 most visited attractions.
-- =====================================================

SELECT
    Attraction,
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master
GROUP BY Attraction
ORDER BY Total_Visits DESC
LIMIT 10;


-- =====================================================
-- QUESTION 6: Find the top 10 countries based on
-- the number of unique tourists.
-- =====================================================

SELECT
    UserCountry,
    COUNT(DISTINCT UserId) AS Total_Tourists
FROM tourism_master
WHERE UserCountry IS NOT NULL
GROUP BY UserCountry
ORDER BY Total_Tourists DESC
LIMIT 10;


-- =====================================================
-- QUESTION 7: Find the number of visits by each
-- visit mode.
-- =====================================================

SELECT
    VisitModeName,
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master
GROUP BY VisitModeName
ORDER BY Total_Visits DESC;


-- =====================================================
-- QUESTION 8: Calculate the average rating of each
-- attraction.
-- =====================================================

SELECT
    Attraction,
    ROUND(AVG(Rating), 2) AS Average_Rating,
    COUNT(Rating) AS Total_Reviews
FROM tourism_master
GROUP BY Attraction
ORDER BY Average_Rating DESC;


-- =====================================================
-- QUESTION 9: Find attractions having an average
-- rating below 3.
-- =====================================================

SELECT
    Attraction,
    ROUND(AVG(Rating), 2) AS Average_Rating,
    COUNT(Rating) AS Total_Reviews
FROM tourism_master
GROUP BY Attraction
HAVING AVG(Rating) < 3
ORDER BY Average_Rating ASC;


-- =====================================================
-- QUESTION 10: Find the total number of visits
-- for each attraction category.
-- =====================================================

SELECT
    AttractionCategory,
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master
GROUP BY AttractionCategory
ORDER BY Total_Visits DESC;



-- =====================================================
-- QUESTION 11: Find the number of unique tourists
-- from each continent.
-- =====================================================

SELECT
    UserContinent,
    COUNT(DISTINCT UserId) AS Total_Tourists
FROM tourism_master
WHERE UserContinent IS NOT NULL
GROUP BY UserContinent
ORDER BY Total_Tourists DESC;


-- =====================================================
-- QUESTION 12: Calculate the average rating for
-- each visit mode.
-- =====================================================

SELECT
    VisitModeName,
    ROUND(AVG(Rating), 2) AS Average_Rating,
    COUNT(Rating) AS Total_Reviews
FROM tourism_master
GROUP BY VisitModeName
ORDER BY Average_Rating DESC;


-- =====================================================
-- QUESTION 13: Find the total number of visits
-- in each month.
-- =====================================================

SELECT
    VisitMonth,
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master
GROUP BY VisitMonth
ORDER BY VisitMonth ASC;


-- =====================================================
-- QUESTION 14: Find the total number of visits
-- in each year.
-- =====================================================

SELECT
    VisitYear,
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master
GROUP BY VisitYear
ORDER BY VisitYear ASC;


-- =====================================================
-- QUESTION 15: Find attractions that have received
-- more than 100 reviews.
-- =====================================================

SELECT
    Attraction,
    COUNT(Rating) AS Total_Reviews,
    ROUND(AVG(Rating), 2) AS Average_Rating
FROM tourism_master
GROUP BY Attraction
HAVING COUNT(Rating) > 100
ORDER BY Total_Reviews DESC;


-- =====================================================
-- QUESTION 16: Find the top 5 highest-rated attractions.
-- Include only attractions with at least 20 reviews.
-- =====================================================

SELECT
    Attraction,
    ROUND(AVG(Rating), 2) AS Average_Rating,
    COUNT(Rating) AS Total_Reviews
FROM tourism_master
GROUP BY Attraction
HAVING COUNT(Rating) >= 20
ORDER BY Average_Rating DESC
LIMIT 5;


-- =====================================================
-- QUESTION 17: Find the most popular attraction
-- in each tourist home country.
-- =====================================================

WITH CountryAttractionVisits AS (
    SELECT
        UserCountry,
        Attraction,
        COUNT(DISTINCT TransactionId) AS Total_Visits
    FROM tourism_master
    WHERE UserCountry IS NOT NULL
      AND Attraction IS NOT NULL
    GROUP BY UserCountry, Attraction
),
RankedAttractions AS (
    SELECT
        UserCountry,
        Attraction,
        Total_Visits,
        DENSE_RANK() OVER (
            PARTITION BY UserCountry
            ORDER BY Total_Visits DESC
        ) AS Attraction_Rank
    FROM CountryAttractionVisits
)
SELECT
    UserCountry,
    Attraction,
    Total_Visits
FROM RankedAttractions
WHERE Attraction_Rank = 1
ORDER BY UserCountry;


-- =====================================================
-- QUESTION 18: Calculate the average tourist rating
-- for each year.
-- =====================================================

SELECT
    VisitYear,
    ROUND(AVG(Rating), 2) AS Average_Rating,
    COUNT(Rating) AS Total_Reviews
FROM tourism_master
GROUP BY VisitYear
ORDER BY VisitYear ASC;


-- =====================================================
-- QUESTION 19: Find the top 5 most visited attractions
-- within each attraction category.
-- =====================================================

WITH CategoryAttractionVisits AS (
    SELECT
        AttractionCategory,
        Attraction,
        COUNT(DISTINCT TransactionId) AS Total_Visits
    FROM tourism_master
    WHERE AttractionCategory IS NOT NULL
      AND Attraction IS NOT NULL
    GROUP BY AttractionCategory, Attraction
),
RankedCategoryAttractions AS (
    SELECT
        AttractionCategory,
        Attraction,
        Total_Visits,
        DENSE_RANK() OVER (
            PARTITION BY AttractionCategory
            ORDER BY Total_Visits DESC
        ) AS Attraction_Rank
    FROM CategoryAttractionVisits
)
SELECT
    AttractionCategory,
    Attraction,
    Total_Visits,
    Attraction_Rank
FROM RankedCategoryAttractions
WHERE Attraction_Rank <= 5
ORDER BY AttractionCategory, Attraction_Rank;


-- =====================================================
-- QUESTION 20: Find the number of visits by each
-- visit mode across different tourist continents.
-- =====================================================

SELECT
    UserContinent,
    VisitModeName,
    COUNT(DISTINCT TransactionId) AS Total_Visits
FROM tourism_master
WHERE UserContinent IS NOT NULL
GROUP BY UserContinent, VisitModeName
ORDER BY UserContinent, Total_Visits DESC;


-- =====================================================
-- END OF TOURISM BUSINESS ANALYSIS QUERIES
-- =====================================================

