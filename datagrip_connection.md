# DataGrip 连接配置指南

## 连接信息

### 基本配置
- **数据源类型**: MySQL
- **主机**: `localhost` 或 `127.0.0.1`
- **端口**: `3306`
- **数据库**: `userdb`
- **用户**: `root`
- **密码**: `root123`

### 详细步骤

1. **打开 DataGrip**
   - 点击左上角 `+` 按钮
   - 选择 `Data Source` → `MySQL`

2. **填写连接信息**
   ```
   Host: localhost
   Port: 3306
   Database: userdb
   User: root
   Password: root123
   ```

3. **高级设置（可选）**
   - 在 `Advanced` 标签页中，可以设置：
     - `useSSL`: `false`（本地开发通常不需要）
     - `characterEncoding`: `utf8mb4`
     - `useUnicode`: `true`

4. **测试连接**
   - 点击 `Test Connection` 按钮
   - 如果提示需要下载驱动，点击 `Download` 下载 MySQL JDBC 驱动

5. **保存并连接**
   - 点击 `OK` 保存配置
   - 连接成功后，在左侧数据库树中展开：
     ```
     localhost@localhost
       └── userdb
           └── Tables
               └── users  ← 您的用户表
     ```

## 查看表数据

连接成功后，您可以：

1. **查看表结构**
   - 右键点击 `users` 表 → `Modify Table` 或直接双击表名

2. **查看表数据**
   - 右键点击 `users` 表 → `Open Table` 或直接双击表名
   - 在右侧会显示所有用户数据

3. **执行 SQL 查询**
   - 右键点击 `userdb` 数据库 → `New` → `Query Console`
   - 输入 SQL 查询，例如：
     ```sql
     SELECT * FROM users;
     SELECT COUNT(*) as total FROM users;
     SELECT name, email, age FROM users ORDER BY name;
     ```

## 当前数据库内容

根据最新查询，`users` 表包含以下字段：
- `id` (varchar(36), PRIMARY KEY) - 用户唯一标识
- `name` (varchar(100)) - 用户姓名
- `email` (varchar(255), UNIQUE) - 用户邮箱（唯一）
- `age` (int, nullable) - 用户年龄

当前表中有 **4 条记录**。

