-- Generated with AI assistance (Claude). Compatible with MySQL 8 and the tables
-- created by the Django migrations in this project.
-- Dates are stored in UTC (USE_TZ=True).
SET NAMES utf8mb4;

-- Insertion order respects the foreign keys:
-- users, locations, equipment_models, sensor_models -> microcontrollers -> sensors

-- Password of every user below: senha12345

INSERT INTO `users` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`, `role`, `profile_photo`) VALUES
  (1, 'pbkdf2_sha256$600000$saltsensores01$FRLSqBDui+HDLZlMlRz0GwTlriNzE9DxsugHYMtbzw0=', NULL, 1, 'admin', 'Administrator', 'System', 'admin@iot.local', 1, 1, '2026-10-01 12:00:00.000000', 'ADMIN', ''),
  (2, 'pbkdf2_sha256$600000$saltsensores01$FRLSqBDui+HDLZlMlRz0GwTlriNzE9DxsugHYMtbzw0=', NULL, 0, 'maria.souza', 'Maria', 'Souza', 'maria.souza@iot.local', 0, 1, '2026-10-01 12:00:00.000000', 'USER', ''),
  (3, 'pbkdf2_sha256$600000$saltsensores01$FRLSqBDui+HDLZlMlRz0GwTlriNzE9DxsugHYMtbzw0=', NULL, 0, 'carlos.lima', 'Carlos', 'Lima', 'carlos.lima@iot.local', 0, 1, '2026-10-01 12:00:00.000000', 'USER', ''),
  (4, 'pbkdf2_sha256$600000$saltsensores01$FRLSqBDui+HDLZlMlRz0GwTlriNzE9DxsugHYMtbzw0=', NULL, 0, 'ana.pereira', 'Ana', 'Pereira', 'ana.pereira@iot.local', 0, 1, '2026-10-01 12:00:00.000000', 'USER', ''),
  (5, 'pbkdf2_sha256$600000$saltsensores01$FRLSqBDui+HDLZlMlRz0GwTlriNzE9DxsugHYMtbzw0=', NULL, 0, 'pedro.alves', 'Pedro', 'Alves', 'pedro.alves@iot.local', 0, 0, '2026-10-01 12:00:00.000000', 'USER', '');

INSERT INTO `locations` (`id`, `name`, `description`, `is_active`) VALUES
  (1, 'Networking Lab', 'Room 101 - block A', 1),
  (2, 'Electronics Lab', 'Room 102 - block A', 1),
  (3, 'Classroom 201', 'First floor - block B', 1),
  (4, 'Classroom 202', 'First floor - block B', 1),
  (5, 'Library', 'Ground floor - block C', 1),
  (6, 'Auditorium', 'Ground floor - block D', 1),
  (7, 'Data Center', 'Basement - block A', 1),
  (8, 'Stockroom', 'Ground floor - block E (deactivated)', 0);

INSERT INTO `equipment_models` (`id`, `name`, `manufacturer`, `description`) VALUES
  (1, 'ESP32 DevKit V1', 'Espressif', 'Dual-core microcontroller with Wi-Fi and Bluetooth'),
  (2, 'ESP8266 NodeMCU', 'Espressif', 'Low-cost microcontroller with Wi-Fi'),
  (3, 'Arduino Uno R3', 'Arduino', 'Board based on the ATmega328P'),
  (4, 'Raspberry Pi Pico W', 'Raspberry Pi', 'RP2040 microcontroller with Wi-Fi');

INSERT INTO `sensor_models` (`id`, `name`, `manufacturer`, `description`) VALUES
  (1, 'DHT22', 'Aosong', 'Temperature and humidity'),
  (2, 'DS18B20', 'Maxim Integrated', 'Waterproof digital temperature'),
  (3, 'LDR 5mm', 'Generic', 'Light-dependent resistor'),
  (4, 'BH1750', 'ROHM', 'Digital luminosity sensor'),
  (5, 'HC-SR501', 'Generic', 'PIR presence/passage sensor');

INSERT INTO `microcontrollers` (`id`, `equipment_model_id`, `location_id`, `mac_address`, `latitude`, `longitude`, `notes`, `registered_at`, `is_active`) VALUES
  (1, 1, 1, 'A4:CF:12:00:10:01', -22.90544, -47.06074, 'Monitoring node 01', '2026-10-02 09:01:00.000000', 1),
  (2, 1, 1, 'A4:CF:12:00:10:02', -22.90532, -47.06065, 'Monitoring node 02', '2026-10-02 09:02:00.000000', 1),
  (3, 2, 2, 'A4:CF:12:00:10:03', -22.9052, -47.06056, 'Monitoring node 03', '2026-10-02 09:03:00.000000', 1),
  (4, 1, 3, 'A4:CF:12:00:10:04', -22.90508, -47.06047, 'Monitoring node 04', '2026-10-02 09:04:00.000000', 1),
  (5, 4, 4, 'A4:CF:12:00:10:05', -22.90496, -47.06038, 'Monitoring node 05', '2026-10-02 09:05:00.000000', 1),
  (6, 1, 5, 'A4:CF:12:00:10:06', -22.90484, -47.06029, 'Monitoring node 06', '2026-10-02 09:06:00.000000', 1),
  (7, 3, 6, 'A4:CF:12:00:10:07', -22.90472, -47.0602, 'Monitoring node 07', '2026-10-02 09:07:00.000000', 1),
  (8, 2, 7, 'A4:CF:12:00:10:08', -22.9046, -47.06011, 'Monitoring node 08', '2026-10-02 09:08:00.000000', 1),
  (9, 1, 7, 'A4:CF:12:00:10:09', -22.90448, -47.06002, 'Monitoring node 09', '2026-10-02 09:09:00.000000', 1),
  (10, 4, 2, 'A4:CF:12:00:10:0A', -22.90436, -47.05993, 'Monitoring node 10', '2026-10-02 09:10:00.000000', 1),
  (11, 1, 3, 'A4:CF:12:00:10:0B', -22.90424, -47.05984, 'Monitoring node 11', '2026-10-02 09:11:00.000000', 0),
  (12, 2, 8, 'A4:CF:12:00:10:0C', -22.90412, -47.05975, 'Monitoring node 12', '2026-10-02 09:12:00.000000', 0);

INSERT INTO `sensors` (`id`, `sensor_model_id`, `microcontroller_id`, `kind`, `unit`, `is_active`, `registered_at`) VALUES
  (1, 1, 1, 'TEMP', 'C', 1, '2026-10-02 10:01:00.000000'),
  (2, 1, 1, 'HUMI', '%', 1, '2026-10-02 10:02:00.000000'),
  (3, 1, 2, 'TEMP', 'C', 1, '2026-10-02 10:03:00.000000'),
  (4, 1, 2, 'HUMI', '%', 1, '2026-10-02 10:04:00.000000'),
  (5, 3, 2, 'LUMI', 'LUX', 1, '2026-10-02 10:05:00.000000'),
  (6, 2, 3, 'TEMP', 'C', 1, '2026-10-02 10:06:00.000000'),
  (7, 1, 3, 'HUMI', '%', 1, '2026-10-02 10:07:00.000000'),
  (8, 5, 3, 'PASS', 'UNIT', 1, '2026-10-02 10:08:00.000000'),
  (9, 1, 4, 'TEMP', 'C', 0, '2026-10-02 10:09:00.000000'),
  (10, 1, 4, 'HUMI', '%', 1, '2026-10-02 10:10:00.000000'),
  (11, 3, 4, 'LUMI', 'LUX', 1, '2026-10-02 10:11:00.000000'),
  (12, 2, 5, 'TEMP', 'C', 1, '2026-10-02 10:12:00.000000'),
  (13, 1, 5, 'HUMI', '%', 1, '2026-10-02 10:13:00.000000'),
  (14, 2, 6, 'TEMP', 'C', 1, '2026-10-02 10:14:00.000000'),
  (15, 1, 6, 'HUMI', '%', 1, '2026-10-02 10:15:00.000000'),
  (16, 4, 6, 'LUMI', 'LUX', 1, '2026-10-02 10:16:00.000000'),
  (17, 5, 6, 'PASS', 'UNIT', 0, '2026-10-02 10:17:00.000000'),
  (18, 2, 7, 'TEMP', 'C', 1, '2026-10-02 10:18:00.000000'),
  (19, 1, 7, 'HUMI', '%', 1, '2026-10-02 10:19:00.000000'),
  (20, 2, 8, 'TEMP', 'C', 1, '2026-10-02 10:20:00.000000'),
  (21, 1, 8, 'HUMI', '%', 1, '2026-10-02 10:21:00.000000'),
  (22, 4, 8, 'LUMI', 'LUX', 1, '2026-10-02 10:22:00.000000'),
  (23, 1, 9, 'TEMP', 'C', 1, '2026-10-02 10:23:00.000000'),
  (24, 1, 9, 'HUMI', '%', 1, '2026-10-02 10:24:00.000000'),
  (25, 5, 9, 'PASS', 'UNIT', 1, '2026-10-02 10:25:00.000000'),
  (26, 2, 10, 'TEMP', 'C', 1, '2026-10-02 10:26:00.000000'),
  (27, 1, 10, 'HUMI', '%', 1, '2026-10-02 10:27:00.000000'),
  (28, 4, 10, 'LUMI', 'LUX', 1, '2026-10-02 10:28:00.000000'),
  (29, 1, 11, 'TEMP', 'C', 1, '2026-10-02 10:29:00.000000'),
  (30, 1, 11, 'HUMI', '%', 1, '2026-10-02 10:30:00.000000'),
  (31, 1, 12, 'TEMP', 'C', 1, '2026-10-02 10:31:00.000000');
