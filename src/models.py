"""
Data models for the apartment management system.
"""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """Configuration parameters for the apartment management system.

    Attributes
    ----------
    apartments_json_path : str
        Path to the JSON file containing apartment definitions.
    tenants_json_path : str
        Path to the JSON file containing tenant records.
    transfers_json_path : str
        Path to the JSON file containing financial transfers.
    bills_json_path : str
        Path to the JSON file containing utility and maintenance bills.
    tenants_blacklist_json_path : str
        Path to the JSON file containing blacklisted tenants.
    apartment_events_json_path : str
        Path to the JSON file containing apartment event logs.
    max_transfer_pln : float
        Maximum allowed single incoming transfer amount in PLN.
    max_refund_pln : float
        Maximum allowed single refund amount in PLN.
    """

    #: Path to the JSON file with apartment data.
    apartments_json_path: str = "data/apartments.json"
    #: Path to the JSON file with tenant data.
    tenants_json_path: str = "data/tenants.json"
    #: Path to the JSON file with transfer transactions.
    transfers_json_path: str = "data/transfers.json"
    #: Path to the JSON file with apartment bills.
    bills_json_path: str = "data/bills.json"
    #: Path to the JSON file with tenant blacklist entries.
    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    #: Path to the JSON file with apartment events.
    apartment_events_json_path: str = "data/apartment_events.json"

    #: Maximum permitted positive transfer amount in PLN.
    max_transfer_pln: float = 4500.0
    #: Maximum permitted refund magnitude in PLN.
    max_refund_pln: float = 2500.0


class Room(BaseModel):
    """A room model representing a single rentable space in an apartment.

    Attributes
    ----------
    name : str
        Display name or identifier of the room.
    area_m2 : float
        Floor area of the room in square meters.
    """

    #: Display name or identifier of the room.
    name: str
    #: Floor area of the room in square meters.
    area_m2: float


class Apartment(BaseModel):
    """An apartment model containing details about the property and its rooms.

    Attributes
    ----------
    key : str
        Unique short identifier of the apartment.
    name : str
        Human-readable name of the apartment.
    location : str
        Street address or district location of the apartment.
    area_m2 : float
        Total floor area of the apartment in square meters.
    rooms : Dict[str, Room]
        Mapping of room keys to ``Room`` instances inside the apartment.
    """

    #: Unique short identifier of the apartment.
    key: str
    #: Human-readable name of the apartment.
    name: str
    #: Street address or district location.
    location: str
    #: Total floor area in square meters.
    area_m2: float
    #: Dictionary mapping room identifiers to Room objects.
    rooms: Dict[str, Room]

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """Load apartments from a JSON file and return a dictionary of Apartment instances.

        Args
        ----
            file_path (str): Path to the input JSON file.

        Returns
        -------
            Dict[str, Apartment]: Dictionary mapping apartment keys to ``Apartment`` objects.

        Raises
        ------
            AssertionError: If the root JSON structure is not a dictionary.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """A tenant model in the apartment management system.

    Attributes
    ----------
    name : str
        Full name of the tenant.
    apartment : str
        Key of the apartment assigned to the tenant.
    room : str
        Key of the room occupied by the tenant.
    rent_pln : float
        Monthly base rent amount in PLN.
    deposit_pln : float
        Required security deposit amount in PLN.
    date_agreement_from : str
        Rental agreement start date in ``YYYY-MM-DD`` format.
    date_agreement_to : str
        Rental agreement end date in ``YYYY-MM-DD`` format.
    """

    #: Full name of the tenant.
    name: str
    #: Key of the assigned apartment.
    apartment: str
    #: Key of the occupied room.
    room: str
    #: Monthly base rent in PLN.
    rent_pln: float
    #: Required security deposit in PLN.
    deposit_pln: float
    #: Agreement start date (YYYY-MM-DD).
    date_agreement_from: str
    #: Agreement end date (YYYY-MM-DD).
    date_agreement_to: str

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """Load tenants from a JSON file and return a dictionary of Tenant instances.

        Args
        ----
            file_path (str): Path to the input JSON file.

        Returns
        -------
            Dict[str, Tenant]: Dictionary mapping tenant keys to ``Tenant`` objects.

        Raises
        ------
            AssertionError: If the root JSON structure is not a dictionary.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """A blacklist entry for a tenant in the apartment management system.

    Attributes
    ----------
    tenant : str
        Full name of the blacklisted tenant.
    reason : str
        Description explaining why the tenant was blacklisted.
    """

    #: Full name of the blacklisted tenant.
    tenant: str
    #: Reason for placing the tenant on the blacklist.
    reason: str

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """Load tenant blacklist entries from a JSON file.

        Args
        ----
            file_path (str): Path to the input JSON file.

        Returns
        -------
            List[TenantBlacklistEntry]: List of ``TenantBlacklistEntry`` instances.

        Raises
        ------
            AssertionError: If the root JSON structure is not a list.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """A transfer model representing a financial transaction in the apartment management system.

    Attributes
    ----------
    amount_pln : float
        Transaction amount in PLN (negative values indicate refunds).
    date : str
        Booking date of the transfer in ``YYYY-MM-DD`` format.
    settlement_year : int | None
        Accounting year to which the transfer applies, if assigned.
    settlement_month : int | None
        Accounting month (1-12) to which the transfer applies, if assigned.
    tenant : str
        Key identifying the tenant associated with the transfer.
    type : str | None
        Optional category of the transfer (e.g., ``"rent"``, ``"deposit"``).
    """

    #: Transaction amount in PLN.
    amount_pln: float
    #: Transaction booking date (YYYY-MM-DD).
    date: str
    #: Target settlement year, if applicable.
    settlement_year: int | None
    #: Target settlement month (1-12), if applicable.
    settlement_month: int | None
    #: Key of the tenant making or receiving the transfer.
    tenant: str
    #: Optional transfer classification (e.g., "deposit").
    type: str | None = None

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """Load transfers from a JSON file and return a list of Transfer instances.

        Args
        ----
            file_path (str): Path to the input JSON file.

        Returns
        -------
            List[Transfer]: List of ``Transfer`` instances.

        Raises
        ------
            AssertionError: If the root JSON structure is not a list.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """A bill model representing a financial obligation in the apartment management system.

    Attributes
    ----------
    amount_pln : float
        Bill amount due in PLN.
    date_due : str
        Payment deadline in ``YYYY-MM-DD`` format.
    apartment : str
        Key of the apartment to which the bill is assigned.
    settlement_year : int
        Accounting year of the bill.
    settlement_month : int
        Accounting month (1-12) of the bill.
    type : str
        Category of the expense (e.g., electricity, water, internet).
    """

    #: Bill amount due in PLN.
    amount_pln: float
    #: Payment due date (YYYY-MM-DD).
    date_due: str
    #: Key of the billed apartment.
    apartment: str
    #: Accounting year of the bill.
    settlement_year: int
    #: Accounting month (1-12) of the bill.
    settlement_month: int
    #: Expense category (e.g., utilities, internet).
    type: str

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """Load bills from a JSON file and return a list of Bill instances.

        Args
        ----
            file_path (str): Path to the input JSON file.

        Returns
        -------
            List[Bill]: List of ``Bill`` instances.

        Raises
        ------
            AssertionError: If the root JSON structure is not a list.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """An apartment settlement model representing the financial summary for an apartment
    in a given month and year.

    Attributes
    ----------
    key : str
        Unique composite settlement identifier (``<apartment>-<year>-<month>``).
    apartment : str
        Key of the settled apartment.
    month : int
        Settlement month (1-12).
    year : int
        Settlement year.
    total_due_pln : float
        Total sum of bills due for the apartment in PLN.
    total_transfers_pln : float
        Total sum of transfers received for the apartment in PLN.
    balance_pln : float
        Net settlement balance in PLN.
    """

    #: Composite settlement key.
    key: str
    #: Key of the settled apartment.
    apartment: str
    #: Settlement month (1-12).
    month: int
    #: Settlement year.
    year: int
    #: Total sum of bills due in PLN.
    total_due_pln: float
    #: Total sum of received transfers in PLN.
    total_transfers_pln: float = 0.0
    #: Resulting financial balance in PLN.
    balance_pln: float = 0.0


class TenantSettlement(BaseModel):
    """A tenant settlement model representing the financial summary for a tenant
    in a given month and year.

    Attributes
    ----------
    tenant : str
        Full name of the settled tenant.
    apartment_settlement : str
        Reference key of the parent ``ApartmentSettlement``.
    month : int
        Settlement month (1-12).
    year : int
        Settlement year.
    total_due_pln : float
        Tenant's share of total costs due in PLN.
    total_transfers_pln : float
        Total payments made by the tenant in PLN.
    balance_pln : float
        Net tenant balance in PLN.
    """

    #: Full name of the tenant.
    tenant: str
    #: Key of the corresponding apartment settlement.
    apartment_settlement: str
    #: Settlement month (1-12).
    month: int
    #: Settlement year.
    year: int
    #: Tenant's due share in PLN.
    total_due_pln: float
    #: Total payments made by the tenant in PLN.
    total_transfers_pln: float = 0.0
    #: Resulting tenant balance in PLN.
    balance_pln: float = 0.0


class ApartmentEvent(BaseModel):
    """An apartment event model representing an event or issue related to an apartment.

    Attributes
    ----------
    date : str
        Date when the event occurred or was reported (``YYYY-MM-DD``).
    apartment : str
        Key of the apartment where the event took place.
    amount_pln : float | None
        Optional financial cost or damage amount in PLN.
    tenant : str | None
        Optional key or name of the tenant involved in the event.
    description : str
        Detailed description of the event or issue.
    solved : bool
        Flag indicating whether the issue has been resolved.
    """

    #: Date when the event occurred (YYYY-MM-DD).
    date: str
    #: Key of the affected apartment.
    apartment: str
    #: Optional cost associated with the event in PLN.
    amount_pln: float | None = None
    #: Optional tenant related to the event.
    tenant: str | None = None
    #: Detailed description of the event.
    description: str
    #: Resolution status flag (True if resolved).
    solved: bool = False

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """Load apartment events from a JSON file.

        Args
        ----
            file_path (str): Path to the input JSON file.

        Returns
        -------
            List[ApartmentEvent]: List of ``ApartmentEvent`` instances.

        Raises
        ------
            AssertionError: If the root JSON structure is not a list.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
