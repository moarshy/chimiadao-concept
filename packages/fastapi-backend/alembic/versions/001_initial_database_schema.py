"""Initial database schema

Revision ID: 001
Revises:
Create Date: 2025-10-04 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create users table
    op.create_table('users',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('first_name', sa.String(length=100), nullable=True),
        sa.Column('last_name', sa.String(length=100), nullable=True),
        sa.Column('institution', sa.String(length=255), nullable=True),
        sa.Column('research_interests', sa.TEXT(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True),
        sa.Column('is_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_admin', sa.Boolean(), nullable=False, default=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('last_login', sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.create_unique_constraint('uq_users_email', 'users', ['email'])
    op.create_index('ix_users_email', 'users', ['email'])
    op.create_index('ix_users_is_active', 'users', ['is_active'])

    # Create molecules table
    op.create_table('molecules',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, primary_key=True),
        sa.Column('smiles', sa.String(length=1000), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('molecular_formula', sa.String(length=100), nullable=True),
        sa.Column('molecular_weight', sa.Float(), nullable=True),
        sa.Column('inchi', sa.TEXT(), nullable=True),
        sa.Column('inchi_key', sa.String(length=255), nullable=True),
        sa.Column('properties', postgresql.JSONB(), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False),
    )
    op.create_foreign_key('fk_molecules_created_by', 'molecules', 'users', ['created_by'], ['id'])
    op.create_index('ix_molecules_smiles', 'molecules', ['smiles'])
    op.create_index('ix_molecules_created_by', 'molecules', ['created_by'])

    # Create reactions table
    op.create_table('reactions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=True),
        sa.Column('description', sa.TEXT(), nullable=True),
        sa.Column('reactant_smiles', postgresql.ARRAY(sa.String(length=1000)), nullable=False),
        sa.Column('product_smiles', postgresql.ARRAY(sa.String(length=1000)), nullable=False),
        sa.Column('catalyst_smiles', postgresql.ARRAY(sa.String(length=1000)), nullable=True),
        sa.Column('conditions_temperature', sa.Float(), nullable=True),
        sa.Column('conditions_pressure', sa.Float(), nullable=True),
        sa.Column('conditions_ph', sa.Float(), nullable=True),
        sa.Column('conditions_solvent', sa.String(length=100), nullable=True),
        sa.Column('conditions_details', postgresql.JSONB(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False, default='pending'),
        sa.Column('status_message', sa.TEXT(), nullable=True),
        sa.Column('mol_adt_validation', postgresql.JSONB(), nullable=True),
        sa.Column('plutus_validation', postgresql.JSONB(), nullable=True),
        sa.Column('validation_errors', postgresql.JSONB(), nullable=True),
        sa.Column('ipfs_hash', sa.String(length=255), nullable=True),
        sa.Column('transaction_hash', sa.String(length=255), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False),
    )
    op.create_foreign_key('fk_reactions_created_by', 'reactions', 'users', ['created_by'], ['id'])
    op.create_index('ix_reactions_status', 'reactions', ['status'])
    op.create_index('ix_reactions_created_by', 'reactions', ['created_by'])
    op.create_index('ix_reactions_ipfs_hash', 'reactions', ['ipfs_hash'])

    # Create validation_results table
    op.create_table('validation_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False, primary_key=True),
        sa.Column('reaction_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('validation_type', sa.String(length=50), nullable=False),
        sa.Column('service_name', sa.String(length=100), nullable=False),
        sa.Column('is_valid', sa.Boolean(), nullable=False),
        sa.Column('result_data', postgresql.JSONB(), nullable=True),
        sa.Column('error_message', sa.TEXT(), nullable=True),
        sa.Column('execution_time_ms', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
    )
    op.create_foreign_key('fk_validation_results_reaction_id', 'validation_results', 'reactions', ['reaction_id'], ['id'])
    op.create_index('ix_validation_results_reaction_id', 'validation_results', ['reaction_id'])
    op.create_index('ix_validation_results_validation_type', 'validation_results', ['validation_type'])


def downgrade() -> None:
    op.drop_table('validation_results')
    op.drop_table('reactions')
    op.drop_table('molecules')
    op.drop_table('users')