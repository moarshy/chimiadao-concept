"""HTTP client for mol-adt service."""

from typing import Dict, Any, List, Optional
import structlog
from pydantic import BaseModel

from app.clients.base import BaseServiceClient
from app.config import settings

logger = structlog.get_logger()


# Pydantic models for mol-adt API
class ValidationOptions(BaseModel):
    """Options for molecule validation."""
    includeProperties: bool = True
    validateStructure: bool = True
    calculateDescriptors: bool = True


class ValidationRequest(BaseModel):
    """Request for molecule validation."""
    sdfContent: Optional[str] = None
    smiles: Optional[str] = None
    options: ValidationOptions = ValidationOptions()


class PropertyRequest(BaseModel):
    """Request for property calculation."""
    sdfContent: Optional[str] = None
    smiles: Optional[str] = None
    properties: List[str] = []  # Specific properties to calculate


class ReactionAnalysisRequest(BaseModel):
    """Request for reaction analysis."""
    reactantSmiles: List[str]
    productSmiles: List[str]
    catalystSmiles: List[str] = []
    conditions: Optional[Dict[str, Any]] = None


class MolADTClient(BaseServiceClient):
    """HTTP client for mol-adt service."""

    def __init__(self, service_url: Optional[str] = None):
        super().__init__(
            service_url=service_url or settings.mol_adt_service_url,
            service_name="mol-adt",
            timeout=30.0
        )

    async def validate_molecule(
        self,
        sdf_content: Optional[str] = None,
        smiles: Optional[str] = None,
        options: Optional[ValidationOptions] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Validate a molecule using mol-adt service.

        Args:
            sdf_content: SDF file content
            smiles: SMILES string representation
            options: Validation options
            correlation_id: Request correlation ID

        Returns:
            Validation response from mol-adt service
        """
        if not sdf_content and not smiles:
            raise ValueError("Either sdf_content or smiles must be provided")

        request_data = ValidationRequest(
            sdfContent=sdf_content,
            smiles=smiles,
            options=options or ValidationOptions()
        )

        logger.info(
            "Validating molecule",
            has_sdf=bool(sdf_content),
            has_smiles=bool(smiles),
            correlation_id=correlation_id
        )

        response = await self.post(
            "/validate",
            data=request_data.model_dump(exclude_none=True),
            correlation_id=correlation_id
        )

        logger.info(
            "Molecule validation completed",
            is_valid=response.get("isValid", False),
            has_errors=bool(response.get("errors")),
            has_properties=bool(response.get("properties")),
            correlation_id=correlation_id
        )

        return response

    async def calculate_properties(
        self,
        sdf_content: Optional[str] = None,
        smiles: Optional[str] = None,
        properties: Optional[List[str]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Calculate molecular properties using mol-adt service.

        Args:
            sdf_content: SDF file content
            smiles: SMILES string representation
            properties: List of specific properties to calculate
            correlation_id: Request correlation ID

        Returns:
            Property calculation response from mol-adt service
        """
        if not sdf_content and not smiles:
            raise ValueError("Either sdf_content or smiles must be provided")

        request_data = PropertyRequest(
            sdfContent=sdf_content,
            smiles=smiles,
            properties=properties or []
        )

        logger.info(
            "Calculating molecular properties",
            has_sdf=bool(sdf_content),
            has_smiles=bool(smiles),
            property_count=len(properties or []),
            correlation_id=correlation_id
        )

        response = await self.post(
            "/properties",
            data=request_data.model_dump(exclude_none=True),
            correlation_id=correlation_id
        )

        logger.info(
            "Property calculation completed",
            property_count=len(response.get("properties", {})),
            correlation_id=correlation_id
        )

        return response

    async def analyze_reaction(
        self,
        reactant_smiles: List[str],
        product_smiles: List[str],
        catalyst_smiles: Optional[List[str]] = None,
        conditions: Optional[Dict[str, Any]] = None,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Analyze chemical reaction using mol-adt service.

        Args:
            reactant_smiles: List of reactant SMILES strings
            product_smiles: List of product SMILES strings
            catalyst_smiles: List of catalyst SMILES strings
            conditions: Reaction conditions
            correlation_id: Request correlation ID

        Returns:
            Reaction analysis response from mol-adt service
        """
        if not reactant_smiles or not product_smiles:
            raise ValueError("Both reactant_smiles and product_smiles must be provided")

        request_data = ReactionAnalysisRequest(
            reactantSmiles=reactant_smiles,
            productSmiles=product_smiles,
            catalystSmiles=catalyst_smiles or [],
            conditions=conditions
        )

        logger.info(
            "Analyzing chemical reaction",
            reactant_count=len(reactant_smiles),
            product_count=len(product_smiles),
            catalyst_count=len(catalyst_smiles or []),
            has_conditions=bool(conditions),
            correlation_id=correlation_id
        )

        response = await self.post(
            "/reaction/analyze",
            data=request_data.model_dump(exclude_none=True),
            correlation_id=correlation_id
        )

        logger.info(
            "Reaction analysis completed",
            is_feasible=response.get("isFeasible", False),
            has_analysis=bool(response.get("analysis")),
            correlation_id=correlation_id
        )

        return response

    async def get_sample_molecules(
        self,
        correlation_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get list of sample molecules from mol-adt service.

        Args:
            correlation_id: Request correlation ID

        Returns:
            List of sample molecules
        """
        logger.info("Fetching sample molecules", correlation_id=correlation_id)

        response = await self.get("/samples", correlation_id=correlation_id)

        logger.info(
            "Sample molecules fetched",
            molecule_count=len(response) if isinstance(response, list) else 0,
            correlation_id=correlation_id
        )

        return response

    async def get_sample_molecule(
        self,
        molecule_name: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get specific sample molecule from mol-adt service.

        Args:
            molecule_name: Name of the sample molecule
            correlation_id: Request correlation ID

        Returns:
            Sample molecule information
        """
        logger.info(
            "Fetching sample molecule",
            molecule_name=molecule_name,
            correlation_id=correlation_id
        )

        response = await self.get(f"/samples/{molecule_name}", correlation_id=correlation_id)

        logger.info(
            "Sample molecule fetched",
            molecule_name=molecule_name,
            has_properties=bool(response.get("properties")),
            correlation_id=correlation_id
        )

        return response

    async def quick_validate(
        self,
        smiles: str,
        correlation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Quick validation for real-time UI feedback.

        Args:
            smiles: SMILES string to validate
            correlation_id: Request correlation ID

        Returns:
            Quick validation result
        """
        # Use basic validation options for speed
        options = ValidationOptions(
            includeProperties=False,
            validateStructure=True,
            calculateDescriptors=False
        )

        return await self.validate_molecule(
            smiles=smiles,
            options=options,
            correlation_id=correlation_id
        )