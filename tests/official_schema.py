"""O schema oficial em SQL, escrito à mão para não depender dos models nem das migrations.

É o `zeus_authority.sql` com `users.password` como `text` (ADR-0001), e também o que as versões
anteriores ao uso de migrations criavam, salvo pelo nome da coluna `user_roles.role_id`.
"""

OFFICIAL_SCHEMA = """
CREATE TABLE roles (
    id uuid NOT NULL PRIMARY KEY,
    name varchar(128) NOT NULL UNIQUE,
    description text,
    active boolean NOT NULL
);
CREATE INDEX idx_roles_name_3e8175 ON roles (name);
CREATE INDEX idx_roles_active_98857f ON roles (active);
CREATE TABLE users (
    id uuid NOT NULL PRIMARY KEY,
    full_name varchar(256) NOT NULL,
    email varchar(256) NOT NULL UNIQUE,
    password text NOT NULL,
    active boolean NOT NULL,
    is_admin boolean NOT NULL
);
CREATE INDEX idx_users_email_133a6f ON users (email);
CREATE INDEX idx_users_active_6e8c02 ON users (active);
CREATE INDEX idx_users_is_admi_70b49f ON users (is_admin);
CREATE TABLE user_roles (
    users_id uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    role_id uuid NOT NULL REFERENCES roles (id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX uidx_user_roles_users_i_c62307 ON user_roles (users_id, role_id);
"""

# Bancos de versões antigas: os nomes do índice e da FK também derivam de `roles_id`.
LEGACY_ROLES_ID_SCHEMA = OFFICIAL_SCHEMA.replace("role_id uuid", "roles_id uuid").replace(
    "(users_id, role_id)", "(users_id, roles_id)"
)
