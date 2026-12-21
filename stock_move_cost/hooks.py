import logging

from odoo.tools.sql import column_exists, create_column

_logger = logging.getLogger(__name__)


def _pre_init_stock_move_cost(env):
    _logger.info("stock_move_cost: Starting pre-init hook")

    if not column_exists(env.cr, "stock_move_line", "price_unit_cost"):
        create_column(env.cr, "stock_move_line", "price_unit_cost", "numeric")
    if not column_exists(env.cr, "stock_move_line", "cost"):
        create_column(env.cr, "stock_move_line", "cost", "numeric")
    if not column_exists(env.cr, "stock_move", "price_unit_cost"):
        create_column(env.cr, "stock_move", "price_unit_cost", "numeric")
    if not column_exists(env.cr, "stock_move", "estimated_cost"):
        create_column(env.cr, "stock_move", "estimated_cost", "numeric")
    if not column_exists(env.cr, "stock_move", "cost"):
        create_column(env.cr, "stock_move", "cost", "numeric")

    _logger.info("stock_move_cost: Pre-init hook completed")
