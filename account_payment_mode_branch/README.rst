.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
    :alt: License: AGPL-3

===========================
Account Payment Mode Branch
===========================

The branches of a company can use the payment modes of their parent company, as
Odoo does with the journals, accounts and taxes.

* The payment modes of the parent companies can be read from the branches: the
  multi-company record rule of the payment modes uses ``parent_of``.
* The default payment modes of the partners, and the payment modes of the
  invoices, sales orders and purchase orders, can be chosen among the payment
  modes of the company and of its parent companies.
* When the partner of an invoice changes and it has no payment mode, the payment
  mode of a parent company is kept, as the one of the same company.
* The default payment modes of the partners are company dependent, as in OCA,
  also with a version of ``account_payment_partner`` where they are not. On
  installation, the payment mode of each partner is set for all the companies
  (only for its company if it has one). This way, the OCA version of
  ``account_payment_partner`` can be installed later with a normal update.
* As the accounting is shared, a partner has the same default payment modes in a
  parent company and all its branches. When they are set or changed from any of
  these companies, they are also set in the others where the payment mode can be
  used. On installation, the payment modes of each partner are unified with the
  ones of the parent company or, if it has none, with the only one of the
  branches. Partners with different payment modes in the branches and none in the
  parent company are not changed (a warning is logged).

Uninstallation
==============

The module can only be uninstalled when the OCA version of
``account_payment_partner`` is installed, because the default payment modes of
the partners are stored by company. The record rule gets back its original domain.

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/avanzosc/odoo-addons/issues>`_. In case of trouble,
please check there if your issue has already been reported. If you spotted
it first, help us smash it by providing detailed and welcomed feedback.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Contributors
------------

* Berezi Amubieta <bereziamubieta@avanzosc.es>
* Ana Juaristi <anajuaristi@avanzosc.es>
