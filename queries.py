CREATE_DROPDOWN_TABLE = """
CREATE TABLE IF NOT EXISTS dropdown (
    id INT AUTO_INCREMENT PRIMARY KEY,
    value VARCHAR(255) NOT NULL,
    parent_id INT NULL,
    status INT DEFAULT 1,
    FOREIGN KEY (parent_id) REFERENCES dropdown(id) ON DELETE SET NULL,
    INDEX (value),
    INDEX (parent_id),
    INDEX (status)
)
"""


CREATE_MANUFACTURE_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS manufacture_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    manufacturer INT NOT NULL,
    month INT NOT NULL,
    year INT NOT NULL,
    count INT NOT NULL,
    FOREIGN KEY (manufacturer) REFERENCES dropdown(id) ON DELETE CASCADE,
    INDEX (manufacturer),
    INDEX (month),
    INDEX (year),
    INDEX (count)
)
"""

CREATE_VEHICLE_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS vehicle_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vehicle_class INT NOT NULL,
    month INT NOT NULL,
    year INT NOT NULL,
    count INT NOT NULL,
    FOREIGN KEY (vehicle_class) REFERENCES dropdown(id) ON DELETE CASCADE,
    INDEX (vehicle_class),
    INDEX (month),
    INDEX (year),
    INDEX (count)
)
"""

DELETE_ALL_VEHICLE_DATA = "DELETE FROM vehicle_data"
DELETE_ALL_MANUFACTURE_DATA = "DELETE FROM manufacture_data"

INSERT_VEHICLE_CLASS_FIXTURE = """
-- Insert VEHICLE CLASS parent
INSERT INTO dropdown (value, parent_id, status) VALUES ('VEHICLE CLASS', NULL, 1);
SET @vehicle_class_id = LAST_INSERT_ID();

-- ======================
-- Add 2W, 3W, 4W under VEHICLE CLASS
-- ======================
INSERT INTO dropdown (value, parent_id, status) VALUES
('2W', @vehicle_class_id, 1),
('3W', @vehicle_class_id, 1),
('4W', @vehicle_class_id, 1);

-- Get IDs for 2W, 3W, 4W under VEHICLE CLASS
SELECT id INTO @id_2w FROM dropdown WHERE value = '2W' AND parent_id = @vehicle_class_id;
SELECT id INTO @id_3w FROM dropdown WHERE value = '3W' AND parent_id = @vehicle_class_id;
SELECT id INTO @id_4w FROM dropdown WHERE value = '4W' AND parent_id = @vehicle_class_id;

-- ======================
-- Children under 2W
-- ======================
INSERT INTO dropdown (value, parent_id, status) VALUES
('ADAPTED VEHICLE', @id_2w, 1),
('M-CYCLE/SCOOTER', @id_2w, 1),
('M-CYCLE/SCOOTER-WITH SIDE CAR', @id_2w, 1),
('MOPED', @id_2w, 1),
('MOTOR CYCLE/SCOOTER-SIDECAR(T)', @id_2w, 1),
('MOTOR CYCLE/SCOOTER-USED FOR HIRE', @id_2w, 1),
('MOTORISED CYCLE (CC > 25CC)', @id_2w, 1);

-- ======================
-- Children under 3W
-- ======================
INSERT INTO dropdown (value, parent_id, status) VALUES
('E-RICKSHAW(P)', @id_3w, 1),
('E-RICKSHAW WITH CART (G)', @id_3w, 1),
('THREE WHEELER (GOODS)', @id_3w, 1),
('THREE WHEELER (PASSENGER)', @id_3w, 1),
('THREE WHEELER (PERSONAL)', @id_3w, 1);

-- ======================
-- Children under 4W
-- ======================
INSERT INTO dropdown (value, parent_id, status) VALUES
('ADAPTED VEHICLE', @id_4w, 1),
('MOTOR CAR', @id_4w, 1),
('OMNI BUS (PRIVATE USE)', @id_4w, 1),
('PRIVATE SERVICE VEHICLE (INDIVIDUAL USE)', @id_4w, 1),
('QUADRICYCLE (PRIVATE)', @id_4w, 1);
"""

INSERT_MANUFACTURE_DATA = """
INSERT INTO manufacture_data (manufacturer, month, year, count)
VALUES (%s, %s, %s, %s)
"""

INSERT_VEHICLE_DATA = """
INSERT INTO vehicle_data (vehicle_class, month, year, count)
VALUES (%s, %s, %s, %s)
"""

GET_YOY_GROWTH_BASE = """
WITH vd_norm AS (
  SELECT
    CASE vd.year
      WHEN 1 THEN 2024
      WHEN 2 THEN 2025
      ELSE vd.year
    END AS year_num,
    vd.month,
    d_class.value AS category,
    vd.count AS registrations,
    STR_TO_DATE(CONCAT(
      CASE vd.year WHEN 1 THEN '2024' WHEN 2 THEN '2025' ELSE vd.year END,
      '-', LPAD(vd.month, 2, '0'), '-01'
    ), '%Y-%m-%d') AS dt
  FROM vehicle_data vd
  JOIN dropdown d_class
    ON vd.vehicle_class = d_class.id
),
yearly AS (
  SELECT
    category,
    year_num AS year,
    SUM(registrations) AS total_reg
  FROM vd_norm
  WHERE dt BETWEEN %s AND %s
    AND category IN ({cat_placeholders})
  GROUP BY category, year_num
)
SELECT
  category,
  year,
  ROUND(
    (total_reg - LAG(total_reg) OVER (PARTITION BY category ORDER BY year))
    / NULLIF(LAG(total_reg) OVER (PARTITION BY category ORDER BY year), 0) * 100
  , 2) AS growth
FROM yearly
ORDER BY category, year;
"""

GET_QOQ_GROWTH_BASE = """
WITH vd_norm AS (
  SELECT
    CASE vd.year
      WHEN 1 THEN 2024
      WHEN 2 THEN 2025
      ELSE vd.year
    END AS year_num,
    vd.month,
    d_class.value AS category,
    vd.count AS registrations,
    STR_TO_DATE(CONCAT(
      CASE vd.year WHEN 1 THEN '2024' WHEN 2 THEN '2025' ELSE vd.year END,
      '-', LPAD(vd.month, 2, '0'), '-01'
    ), '%Y-%m-%d') AS dt
  FROM vehicle_data vd
  JOIN dropdown d_class
    ON vd.vehicle_class = d_class.id
),
quarterly AS (
  SELECT
    category,
    year_num AS year,
    QUARTER(dt) AS quarter,
    SUM(registrations) AS total_reg
  FROM vd_norm
  WHERE dt BETWEEN %s AND %s
    AND category IN ({cat_placeholders})
  GROUP BY category, year_num, QUARTER(dt)
)
SELECT
  category,
  year,
  quarter,
  ROUND(
    (total_reg - LAG(total_reg) OVER (PARTITION BY category, year ORDER BY quarter))
    / NULLIF(LAG(total_reg) OVER (PARTITION BY category, year ORDER BY quarter), 0) * 100
  , 2) AS growth
FROM quarterly
ORDER BY category, year, quarter;
"""
