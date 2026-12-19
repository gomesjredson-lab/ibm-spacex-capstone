-- sites
SELECT DISTINCT Launch_Site FROM SPACEXTBL ORDER BY Launch_Site;

-- ccafs
SELECT Date, Booster_Version, Launch_Site FROM SPACEXTBL WHERE Launch_Site LIKE 'CCA%' ORDER BY Date LIMIT 5;

-- nasa_payload
SELECT SUM(PAYLOAD_MASS__KG_) AS Total_Payload_Mass FROM SPACEXTBL WHERE Customer='NASA (CRS)';

-- f9_v11_mean
SELECT AVG(PAYLOAD_MASS__KG_) AS Avg_Payload_Mass FROM SPACEXTBL WHERE Booster_Version LIKE 'F9 v1.1%';

-- first_ground_success
SELECT MIN(Date) AS First_Ground_Pad_Success FROM SPACEXTBL WHERE Landing_Outcome='Success (ground pad)';

-- drone_success
SELECT Booster_Version, PAYLOAD_MASS__KG_, Date FROM SPACEXTBL WHERE Landing_Outcome='Success (drone ship)' AND PAYLOAD_MASS__KG_ BETWEEN 4000 AND 6000 ORDER BY Date;

-- mission_outcomes
SELECT Mission_Outcome, COUNT(*) AS n FROM SPACEXTBL GROUP BY Mission_Outcome ORDER BY n DESC;

-- max_payload
SELECT Booster_Version, PAYLOAD_MASS__KG_, Date FROM SPACEXTBL WHERE PAYLOAD_MASS__KG_=(SELECT MAX(PAYLOAD_MASS__KG_) FROM SPACEXTBL) ORDER BY Date;

-- 2015_failures
SELECT Date, Launch_Site, Landing_Outcome FROM SPACEXTBL WHERE substr(Date,1,4)='2015' AND Landing_Outcome LIKE 'Failure%' ORDER BY Date;

-- landing_rank
SELECT Landing_Outcome, COUNT(*) AS n FROM SPACEXTBL WHERE Date BETWEEN '2010-06-04' AND '2017-03-20' GROUP BY Landing_Outcome ORDER BY n DESC;

-- site_summary
SELECT Launch_Site, COUNT(*) AS missions, SUM(CASE WHEN Mission_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) AS mission_success, ROUND(100.0*SUM(CASE WHEN Mission_Outcome LIKE 'Success%' THEN 1 ELSE 0 END)/COUNT(*),1) AS mission_success_pct, SUM(PAYLOAD_MASS__KG_) AS payload_kg FROM SPACEXTBL GROUP BY Launch_Site ORDER BY missions DESC;

-- year_summary
SELECT substr(Date,1,4) AS year, COUNT(*) AS missions, SUM(CASE WHEN Mission_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) AS mission_success FROM SPACEXTBL GROUP BY year ORDER BY year;

