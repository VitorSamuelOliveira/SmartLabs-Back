# Prompt para Geração dos SQLs de Seed

Gere 8 arquivos SQL (INSERT) para MySQL com dados do sistema SmartLabs (versão fábrica):

1. **01_users.sql** (2): admin (ADMIN, is_superuser/staff/active=TRUE) + operator (USER), senhas pbkdf2_sha256, campos: id,password,is_superuser,username,first_name,last_name,email,is_staff,is_active,date_joined,role,profile_photo
2. **02_locations.sql** (3): Fábrica Central, Armazém Norte, Prédio Administrativo (todos ativos), campos: id,name,description,is_active
3. **03_equipment_models.sql** (2): ESP32-WROOM-32D (Espressif), Raspberry Pi Pico W (Raspberry Pi Foundation), campos: id,name,manufacturer,description
4. **04_sensor_models.sql** (4): DHT22/AM2302, BME280, BH1750FVI, HC-SR501, campos: id,name,manufacturer,description
5. **05_microcontrollers.sql** (5): 5 ESP32 na Fábrica Central, MACs 00:1A:2B:3C:4D:01-05, coords Campinas/SP, campos: id,equipment_model_id,location_id,mac_address,latitude,longitude,notes,registered_at,is_active
6. **06_sensors.sql** (20): 4 por MCU (TEMP/C, HUMI/%, LUMI/LUX, PASS/UNIT), todos ativos, campos: id,sensor_model_id,microcontroller_id,kind,unit,is_active,registered_at
7. **07_maintenance_records.sql** (5): refs sensor_id 3,18,7,2,12, com technician, performed_at, created_at, campos: id,sensor_id,performed_at,description,technician,created_at
8. **08_audit_logs.sql** (5): criações de 3 locations + 2 equipment_models pelo user_id=1, JSON changes, IP, method, path, campos: id,user_id,action,model_name,object_id,object_repr,changes,timestamp,ip_address,request_method,request_path

MySQL: TRUE/FALSE (maiúsculo), datas 'YYYY-MM-DD HH:MM:SS', IDs explícitos, UTF-8, ordem 01-08 por FK. Executar via `python populate.py` (split por ;).