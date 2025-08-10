CREATE_DROPDOWN_TABLE = """
CREATE TABLE IF NOT EXISTS dropdown (
    id INT AUTO_INCREMENT PRIMARY KEY,
    value VARCHAR(255) NOT NULL,
    parent_id INT DEFAULT 0,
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
    FOREIGN KEY (month) REFERENCES dropdown(id) ON DELETE CASCADE,
    FOREIGN KEY (year) REFERENCES dropdown(id) ON DELETE CASCADE,
    INDEX (manufacturer),
    INDEX (month),
    INDEX (year),
    INDEX (count)
)
"""

CREATE_VEHICLE_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS vehicle_data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vehicle_category INT NOT NULL,
    vehicle_class INT NOT NULL,
    month INT NOT NULL,
    year INT NOT NULL,
    count INT NOT NULL,
    FOREIGN KEY (vehicle_category) REFERENCES dropdown(id) ON DELETE CASCADE,
    FOREIGN KEY (vehicle_class) REFERENCES dropdown(id) ON DELETE CASCADE,
    FOREIGN KEY (month) REFERENCES dropdown(id) ON DELETE CASCADE,
    FOREIGN KEY (year) REFERENCES dropdown(id) ON DELETE CASCADE,
    INDEX (vehicle_category),
    INDEX (vehicle_class),
    INDEX (month),
    INDEX (year),
    INDEX (count)
)
"""

DELETE_ALL_VEHICLE_DATA = "DELETE FROM vehicle_data"
DELETE_ALL_MANUFACTURE_DATA = "DELETE FROM manufacture_data"

INSERT_DROPDOWN_FIXTURE = """
-- Insert VEHICLE TYPE parent
INSERT INTO dropdown (value, parent_id, status) VALUES ('VEHICLE TYPE', NULL, 1);
SET @vehicle_type_id = LAST_INSERT_ID();

-- Insert 4W, 3W, 2W as children of VEHICLE TYPE
INSERT INTO dropdown (value, parent_id, status) VALUES 
('4W', @vehicle_type_id, 1),
('3W', @vehicle_type_id, 1),
('2W', @vehicle_type_id, 1);

-- Store their IDs
SELECT id INTO @id_4w FROM dropdown WHERE value = '4W' AND parent_id = @vehicle_type_id;
SELECT id INTO @id_3w FROM dropdown WHERE value = '3W' AND parent_id = @vehicle_type_id;
SELECT id INTO @id_2w FROM dropdown WHERE value = '2W' AND parent_id = @vehicle_type_id;

-- Insert VEHICLE CATEGORY parent
INSERT INTO dropdown (value, parent_id, status) VALUES ('VEHICLE CATEGORY', NULL, 1);
SET @vehicle_category_id = LAST_INSERT_ID();

-- Insert children of 4W under VEHICLE CATEGORY
INSERT INTO dropdown (value, parent_id, status) VALUES 
('4WIC', @id_4w, 1),
('LMV', @id_4w, 1),
('MMV', @id_4w, 1),
('HMV', @id_4w, 1);

-- Insert children of 3W under VEHICLE CATEGORY
INSERT INTO dropdown (value, parent_id, status) VALUES 
('3WN', @id_3w, 1),
('3WT', @id_3w, 1);

-- Insert children of 2W under VEHICLE CATEGORY
INSERT INTO dropdown (value, parent_id, status) VALUES 
('2WIC', @id_2w, 1),
('2WN', @id_2w, 1),
('2WT', @id_2w, 1);
"""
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



GET_YOY_GROWTH = """
SELECT 
    category,
    year,
    ROUND(
        (SUM(registrations) - LAG(SUM(registrations)) OVER (PARTITION BY category ORDER BY year)) / 
        LAG(SUM(registrations)) OVER (PARTITION BY category ORDER BY year) * 100, 2
    ) AS growth
FROM registrations
WHERE date BETWEEN %s AND %s
  AND category IN %s
  AND manufacturer IN %s
GROUP BY category, year
"""

GET_QOQ_GROWTH = """
SELECT 
    category,
    year,
    quarter,
    ROUND(
        (SUM(registrations) - LAG(SUM(registrations)) OVER (PARTITION BY category, year ORDER BY quarter)) / 
        LAG(SUM(registrations)) OVER (PARTITION BY category, year ORDER BY quarter) * 100, 2
    ) AS growth
FROM registrations
WHERE date BETWEEN %s AND %s
  AND category IN %s
  AND manufacturer IN %s
GROUP BY category, year, quarter
"""