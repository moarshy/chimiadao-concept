"""HTTP client for plutus-validator service."""

from typing import Dict, Any, List, Optional
import structlog
from pydantic import BaseModel

from app.clients.base import BaseServiceClient
from app.config import settings

logger = structlog.get_logger()


# Pydantic models for plutus-validator API
class TransactionRequest(BaseModel):
    """Request for transaction building."""
    reactionData: Dict[str, Any]
    metadata: Dict[str, Any]
    walletAddress: Optional[str] = None
    submitTransaction: bool = False


class TransactionQueryRequest(BaseModel):
    """Request for transaction query."""
    transactionId: Optional[str] = None
    walletAddress: Optional[str] = None
    metadataFilter: Optional[Dict[str, Any]] = None


class MetadataValidationRequest(BaseModel):
    """Request for metadata validation."""
    metadata: Dict[str, Any]
    validateCIP68: bool = True
    validateChemicalData: bool = True


class PlutusValidatorClient(BaseServiceClient):
    """HTTP client for plutus-validator service."""

    def __init__(self, service_url: Optional[str] = None):
        super().__init__(
            service_url=service_url or settings.plutus_validator_service_url,
            service_name="plutus-validator",
            timeout=60.0  # Blockchain operations can take longer
        )

    async def build_transaction(
        self,
        reaction_data: Dict[str, Any],
        metadata: Dict[str, Any],
        wallet_address: Optional[str] = None,
        submit_transaction: bool = False,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build a Cardano transaction for chemical reaction validation.

        Args:
            reaction_data: Chemical reaction data
            metadata: Transaction metadata (CIP-68 compliant)
            wallet_address: Wallet address for transaction signing
            submit_transaction: Whether to submit transaction to blockchain
            correlation_id: Request correlation ID

        Returns:
            Transaction building response from plutus-validator service
        """
        request_data = TransactionRequest(
            reactionData=reaction_data,
            metadata=metadata,
            walletAddress=wallet_address,
            submitTransaction=submit_transaction
        )

        logger.info(
            "Building Cardano transaction",
            has_reaction_data=bool(reaction_data),
            has_metadata=bool(metadata),
            has_wallet=bool(wallet_address),
            submit=submit_transaction,
            correlation_id=correlation_id
        )

        response = await self.post(
            "/transaction/build",
            data=request_data.model_dump(exclude_none=True),
            correlation_id=correlation_id
        )

        logger.info(
            "Transaction building completed",
            transaction_built=response.get("success", False),
            has_transaction_id=bool(response.get("transactionId")),
            has_cbor=bool(response.get("cborHex")),
            correlation_id=correlation_id
        )

        return response

    async def query_transactions(
        self,
        transaction_id: Optional[str] = None,
        wallet_address: Optional[str] = None,
        metadata_filter: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Query transactions from the blockchain.

        Args:
            transaction_id: Specific transaction ID to query
            wallet_address: Filter by wallet address
            metadata_filter: Filter by metadata content
            correlation_id: Request correlation ID

        Returns:
            Transaction query response from plutus-validator service
        """
        request_data = TransactionQueryRequest(
            transactionId=transaction_id,
            walletAddress=wallet_address,
            metadataFilter=metadata_filter
        )

        logger.info(
            "Querying blockchain transactions",
            has_transaction_id=bool(transaction_id),
            has_wallet_filter=bool(wallet_address),
            has_metadata_filter=bool(metadata_filter),
            correlation_id=correlation_id
        )

        response = await self.post(
            "/transaction/query",
            data=request_data.model_dump(exclude_none=True),
            correlation_id=correlation_id
        )

        logger.info(
            "Transaction query completed",
            transaction_count=len(response.get("transactions", [])),
            correlation_id=correlation_id
        )

        return response

    async def get_transaction(
        self,
        transaction_id: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get specific transaction by ID.

        Args:
            transaction_id: Transaction ID to retrieve
            correlation_id: Request correlation ID

        Returns:
            Transaction details from plutus-validator service
        """
        logger.info(
            "Fetching transaction",
            transaction_id=transaction_id,
            correlation_id=correlation_id
        )

        response = await self.get(f"/transaction/{transaction_id}", correlation_id=correlation_id)

        logger.info(
            "Transaction fetched",
            transaction_id=transaction_id,
            has_metadata=bool(response.get("metadata")),
            correlation_id=correlation_id
        )

        return response

    async def validate_metadata(
        self,
        metadata: Dict[str, Any],
        validate_cip68: bool = True,
        validate_chemical_data: bool = True,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate transaction metadata format and content.

        Args:
            metadata: Metadata to validate
            validate_cip68: Whether to validate CIP-68 compliance
            validate_chemical_data: Whether to validate chemical data format
            correlation_id: Request correlation ID

        Returns:
            Metadata validation response from plutus-validator service
        """
        request_data = MetadataValidationRequest(
            metadata=metadata,
            validateCIP68=validate_cip68,
            validateChemicalData=validate_chemical_data
        )

        logger.info(
            "Validating transaction metadata",
            metadata_keys=len(metadata.keys()) if metadata else 0,
            validate_cip68=validate_cip68,
            validate_chemical=validate_chemical_data,
            correlation_id=correlation_id
        )

        response = await self.post(
            "/metadata/validate",
            data=request_data.model_dump(exclude_none=True),
            correlation_id=correlation_id
        )

        logger.info(
            "Metadata validation completed",
            is_valid=response.get("isValid", False),
            has_errors=bool(response.get("errors")),
            correlation_id=correlation_id
        )

        return response

    async def validate_reaction_constraints(
        self,
        reaction_data: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate chemical reaction against blockchain constraints.

        Args:
            reaction_data: Chemical reaction data to validate
            correlation_id: Request correlation ID

        Returns:
            Constraint validation response
        """
        # Create metadata structure for validation
        metadata = {
            "reactionData": reaction_data,
            "validationType": "constraint_validation"
        }

        logger.info(
            "Validating reaction constraints",
            reaction_type=reaction_data.get("reactionType", "unknown"),
            reactant_count=len(reaction_data.get("reactants", [])),
            product_count=len(reaction_data.get("products", [])),
            correlation_id=correlation_id
        )

        response = await self.validate_metadata(
            metadata=metadata,
            validate_cip68=False,
            validate_chemical_data=True,
            correlation_id=correlation_id
        )

        logger.info(
            "Reaction constraint validation completed",
            constraints_valid=response.get("isValid", False),
            has_violations=bool(response.get("constraintViolations")),
            correlation_id=correlation_id
        )

        return response

    async def estimate_transaction_cost(
        self,
        reaction_data: Dict[str, Any],
        metadata: Dict[str, Any],
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Estimate cost of creating a transaction for the reaction.

        Args:
            reaction_data: Chemical reaction data
            metadata: Transaction metadata
            correlation_id: Request correlation ID

        Returns:
            Cost estimation response
        """
        # Build transaction without submitting to get cost estimate
        response = await self.build_transaction(
            reaction_data=reaction_data,
            metadata=metadata,
            submit_transaction=False,
            correlation_id=correlation_id
        )

        # Extract cost information from the response
        cost_info = {
            "estimatedFee": response.get("estimatedFee", 0),
            "minUtxoValue": response.get("minUtxoValue", 0),
            "totalCostAda": response.get("totalCostAda", 0),
            "currency": "ADA"
        }

        logger.info(
            "Transaction cost estimated",
            estimated_fee=cost_info["estimatedFee"],
            total_cost=cost_info["totalCostAda"],
            correlation_id=correlation_id
        )

        return cost_info