"""add cognitive loop tables

Revision ID: 003
Revises: 002
Create Date: 2025-12-07

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add cognitive_stats to users
    op.add_column('users', sa.Column('cognitive_stats', sa.JSON(), nullable=True, comment='Persisted cognitive profile statistics'))

    # 2. Create analysis_reports table
    op.create_table(
        'analysis_reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=True), # Note: Model defined as String, should probably be Integer FK but keeping as String to match model
        sa.Column('conversation_id', sa.Integer(), nullable=True),
        sa.Column('emotional_state', sa.String(length=100), nullable=True),
        sa.Column('risk_level', sa.String(length=50), nullable=True),
        sa.Column('cognitive_distortions', sa.JSON(), nullable=True),
        sa.Column('strategic_advice', sa.Text(), nullable=True),
        sa.Column('dimension_scores', sa.JSON(), nullable=True),
        sa.Column('feedback_score', sa.Float(), nullable=True, comment='User rating (1-5)'),
        sa.Column('feedback_comment', sa.Text(), nullable=True, comment='User feedback text'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_analysis_reports_id'), 'analysis_reports', ['id'], unique=False)
    op.create_index(op.f('ix_analysis_reports_user_id'), 'analysis_reports', ['user_id'], unique=False)

    # 3. Create decision_scenarios table
    op.create_table(
        'decision_scenarios',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('context', sa.Text(), nullable=True),
        sa.Column('options', sa.JSON(), nullable=True),
        sa.Column('cognitive_dimension', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_decision_scenarios_id'), 'decision_scenarios', ['id'], unique=False)

    # 4. Create training_results table
    op.create_table(
        'training_results',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('scenario_id', sa.Integer(), nullable=True),
        sa.Column('user_id', sa.String(), nullable=True),
        sa.Column('user_choice', sa.String(length=50), nullable=True),
        sa.Column('ai_analysis', sa.Text(), nullable=True),
        sa.Column('simulation_data', sa.JSON(), nullable=True),
        sa.Column('score_impact', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['scenario_id'], ['decision_scenarios.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_training_results_id'), 'training_results', ['id'], unique=False)


def downgrade():
    # Drop tables in reverse order
    op.drop_index(op.f('ix_training_results_id'), table_name='training_results')
    op.drop_table('training_results')

    op.drop_index(op.f('ix_decision_scenarios_id'), table_name='decision_scenarios')
    op.drop_table('decision_scenarios')

    op.drop_index(op.f('ix_analysis_reports_user_id'), table_name='analysis_reports')
    op.drop_index(op.f('ix_analysis_reports_id'), table_name='analysis_reports')
    op.drop_table('analysis_reports')

    op.drop_column('users', 'cognitive_stats')
