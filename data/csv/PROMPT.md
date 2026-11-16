# Prompt para Geração dos CSVs de Seed

Gere 7 arquivos CSV para o sistema SmartLabs (monitoramento IoT) com dados realistas em português/inglês:

1. **users.csv** (3 usuários): 1 ADMIN (gestor.estufa) + 2 USER (op.galpao, op.noturno), senha "senha12345", campos: username,first_name,last_name,email,role,password
2. **locations.csv** (6 locais): Greenhouse 1, Warehouse A, Meeting Room, Industrial Kitchen, Reception (ativos), Cold Storage (inativo), campos: name,description,is_active
3. **equipment_models.csv** (3 modelos): ESP32-S3 DevKitC (Espressif), STM32 Nucleo-F446RE (STMicroelectronics), Arduino Nano 33 IoT (Arduino), campos: name,manufacturer,description
4. **sensor_models.csv** (6 modelos): DHT11, SHT31, TSL2561, VEML7700, AM312 (Aosong/Sensirion/AMS/Vishay), campos: name,manufacturer,description
5. **microcontrollers.csv** (5 dispositivos): 5 MCUs distribuídos nos 5 locais ativos, MACs sequenciais 00:1B:44:11:3A:B1-B5, coordenadas Campinas/SP, campos: equipment_model_name,location_name,mac_address,latitude,longitude,notes,is_active
6. **sensors.csv** (20 sensores): 4 por MCU (TEMP/C, HUMI/%, LUMI/LUX, PASS/UNIT), modelos variados por MCU, campos: sensor_model_name,microcontroller_mac,kind,unit,is_active
7. **readings.csv** (100 leituras): 5 horários (7h-11h) × 20 sensores, valores realistas (temp 21-27°C, umid 43-65%, lux 250-960, pass 0-15), campos: id,sensor_id,value,measured_at,created_at

CSV com headers, UTF-8, datas ISO 8601, booleanos True/False. Ordem FK: users → locations → equipment_models → sensor_models → microcontrollers → sensors → readings.