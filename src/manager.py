"""
Manager class for handling apartment management operations.
"""

from typing import List
from datetime import datetime

from src.models import (
    Apartment,
    Bill,
    Parameters,
    Tenant,
    ApartmentEvent,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
    ApartmentSettlement,
)


class Manager:
    """Manager class responsible for loading data and providing business operations
    to manage apartments, tenants, transfers, bills, and apartment events.

    Attributes
    ----------
    parameters : Parameters
        Configuration parameters containing file paths and numeric limits.
    apartments : dict[str, Apartment]
        Dictionary mapping apartment keys to ``Apartment`` instances.
    tenants : dict[str, Tenant]
        Dictionary mapping tenant keys to ``Tenant`` instances.
    transfers : list[Transfer]
        List of all financial transfers recorded in the system.
    bills : list[Bill]
        List of all utility and maintenance bills.
    tenants_blacklist : list[TenantBlacklistEntry]
        List of entries representing blacklisted tenants.
    apartment_events : list[ApartmentEvent]
        List of logged maintenance or incident events for apartments.

    Example
    -------
        >>> manager = Manager(Parameters())
        >>> manager.get_annual_balance(year=2024)
    """

    def __init__(self, parameters: Parameters):
        """Initialize the Manager with configuration parameters and load base datasets.

        Args
        ----
            parameters (Parameters): Configuration object with JSON file paths and validation thresholds.
        """
        #: Configuration parameters containing file paths and numeric limits.
        self.parameters = parameters

        #: Dictionary mapping apartment keys to Apartment objects.
        self.apartments = {}
        #: Dictionary mapping tenant identifiers to Tenant objects.
        self.tenants = {}
        #: List of recorded payment and deposit transfers.
        self.transfers = []
        #: List of apartment bills and operating costs.
        self.bills = []
        #: List of blacklisted tenant records.
        self.tenants_blacklist = []
        #: List of reported events or issues in apartments.
        self.apartment_events = []

        self.load_data()

    def load_data(self):
        """Load core domain datasets from JSON files specified in ``parameters``."""
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """Load optional supplementary datasets (such as apartment events) from JSON files."""
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """Generate a filtered list of events reported for a specific apartment.

        Args
        ----
            apartment_key (str): Unique identifier of the apartment.
            only_unsolved (bool, optional): If True, return only unresolved events. Defaults to True.

        Returns
        -------
            List[ApartmentEvent]: Matching event records for the specified apartment.

        Raises
        ------
            ValueError: If ``apartment_key`` does not exist in ``self.apartments``.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.load_additional_data()
            >>> manager.generate_apartment_events_report("A1", only_unsolved=True)
        """
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return [
            event
            for event in self.apartment_events
            if event.apartment == apartment_key
            and (not event.solved or not only_unsolved)
        ]

    def check_tenants_apartment_keys(self) -> bool:
        """Verify referential integrity between tenants and apartments.

        Returns
        -------
            bool: True if every tenant references an existing apartment key, False otherwise.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_tenants_apartment_keys()
            True
        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """Retrieve an apartment object by its unique key.

        Args
        ----
            apartment_key (str): Unique identifier of the apartment.

        Returns
        -------
            Apartment | None: The matching ``Apartment`` instance, or None if not found.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_apartment("A1")
        """
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """Calculate total bill costs for an apartment, optionally filtered by year and month.

        Args
        ----
            apartment_key (str): Unique identifier of the apartment.
            year (int, optional): Settlement year filter. Defaults to None (all years).
            month (int, optional): Settlement month filter (1-12). Defaults to None (all months).

        Returns
        -------
            float | None: Sum of matching bills in PLN, or None if the apartment does not exist.

        Raises
        ------
            ValueError: If ``month`` is provided and is outside the 1-12 range.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_apartment_costs("A1", year=2024, month=5)
        """
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if (
                bill.apartment == apartment_key
                and (year is None or bill.settlement_year == year)
                and (month is None or bill.settlement_month == month)
            ):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement | None:
        """Build a monthly financial settlement summary for a specific apartment.

        Args
        ----
            apartment_key (str): Unique identifier of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns
        -------
            ApartmentSettlement | None: Calculated settlement object, or None if apartment does not exist.

        Raises
        ------
            ValueError: If ``month`` is outside the 1-12 range.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_settlement("A1", year=2024, month=5)
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None

        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost,
        )

    def create_tenants_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement] | None:
        """Split an apartment settlement equally among all tenants assigned to that apartment.

        Args
        ----
            apartment_settlement (ApartmentSettlement): Aggregated settlement for the apartment.

        Returns
        -------
            List[TenantSettlement] | None: Individual tenant settlements, an empty list if no tenants
            are assigned, or None if the apartment does not exist.

        Raises
        ------
            ValueError: If ``apartment_settlement.month`` is outside the 1-12 range.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> settlement = manager.get_settlement("A1", year=2024, month=5)
            >>> manager.create_tenants_settlements(settlement)
        """
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [
            tenant
            for tenant in self.tenants.values()
            if tenant.apartment == apartment_settlement.apartment
        ]
        if not tenants_in_apartment:
            return []

        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln
                / len(tenants_in_apartment),
            )
            for tenant in tenants_in_apartment
        ]

    def get_debtors(self, apartment_key: str, year: int, month: int) -> List[str]:
        """Identify tenants who paid less than their due share for a given period.

        Args
        ----
            apartment_key (str): Unique identifier of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns
        -------
            List[str]: Names of tenants with underpayments for the specified period.

        Raises
        ------
            ValueError: If ``month`` is outside the 1-12 range.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_debtors("A1", year=2024, month=5)
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        output = []
        settlement = self.get_settlement(apartment_key, year, month)
        tenant_settlements = self.create_tenants_settlements(settlement)

        for tenant_settlement in tenant_settlements:
            tenant_transfers = [
                transfer
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant_settlement.tenant
                and transfer.settlement_year == year
                and transfer.settlement_month == month
            ]
            total_paid = sum(
                transfer.amount_pln
                for transfer in tenant_transfers
                if transfer.settlement_year == year
                and transfer.settlement_month == month
            )
            if total_paid < tenant_settlement.total_due_pln:
                output.append(tenant_settlement.tenant)
        return output

    def calculate_tax(self, year: int, month: int, tax_rate: float) -> float:
        """Calculate rounded monthly tax based on total transfer income.

        Args
        ----
            year (int): Settlement year.
            month (int): Settlement month (1-12).
            tax_rate (float): Tax rate expressed as a decimal (e.g., 0.085 for 8.5%).

        Returns
        -------
            float: Calculated tax amount in PLN rounded to the nearest integer.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.calculate_tax(year=2024, month=5, tax_rate=0.085)
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """Compute the difference between collected deposit transfers and required tenant deposits.

        Returns
        -------
            float: Net deposit balance in PLN (positive means surplus, negative means deficit).

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_deposits()
        """
        total_deposits = 0.0
        total_due = 0.0
        for _, tenant in self.tenants.items():
            total_deposits += sum(
                transfer.amount_pln
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant.name
                and transfer.type == "deposit"
            )
            total_due += tenant.deposit_pln

        return total_deposits - total_due

    def get_annual_balance(self, year: int) -> float:
        """Calculate the net annual financial balance (income minus bills) for a given year.

        Args
        ----
            year (int): The year for which to calculate the balance.

        Returns
        -------
            float: The annual balance in PLN.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.get_annual_balance(year=2024)
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year
        )
        total_due = sum(
            bill.amount_pln for bill in self.bills if bill.settlement_year == year
        )
        return total_income - total_due

    def has_any_bills(self, apartment_key: str, year: int, month: int) -> bool:
        """Check whether any bills are recorded for an apartment in a specific month.

        Args
        ----
            apartment_key (str): Unique identifier of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns
        -------
            bool: True if at least one matching bill exists, False otherwise.

        Raises
        ------
            ValueError: If ``month`` is outside the 1-12 range or ``apartment_key`` does not exist.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.has_any_bills("A1", year=2024, month=5)
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return any(
            bill
            for bill in self.bills
            if bill.apartment == apartment_key
            and bill.settlement_year == year
            and bill.settlement_month == month
        )

    def check_transfers_amount_range(self) -> bool:
        """Validate that all transfer amounts fall within configured min/max limits.

        Returns
        -------
            bool: True if every transfer is within ``[-max_refund_pln, max_transfer_pln]``,
            False otherwise.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_transfers_amount_range()
        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """Check whether a tenant appears on the blacklist.

        Args
        ----
            tenant_name (str): Full name of the tenant to verify.

        Returns
        -------
            bool: True if the tenant is blacklisted, False otherwise.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_tenant_blacklist("Jan Kowalski")
        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """Validate that all transfers belong to known tenants within their rental agreement years.

        Returns
        -------
            bool: True if all transfers reference valid tenants and fall within their agreement
            period, False otherwise.

        Example
        -------
            >>> manager = Manager(Parameters())
            >>> manager.check_transfers_tenant()
        """
        for transfer in self.transfers:
            if transfer.tenant not in self.tenants:
                return False
            if (
                transfer.settlement_year is not None
                and transfer.settlement_month is not None
            ):
                agreement_from = self.tenants[transfer.tenant].date_agreement_from
                agreement_from = datetime.strptime(agreement_from, "%Y-%m-%d").date()
                agreement_to = self.tenants[transfer.tenant].date_agreement_to
                agreement_to = datetime.strptime(agreement_to, "%Y-%m-%d").date()
                if (transfer.settlement_year < agreement_from.year) or (
                    transfer.settlement_year > agreement_to.year
                ):
                    return False

        return True