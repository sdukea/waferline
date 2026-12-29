"""The ontology: the only entity and relationship types the graph may contain."""

from typing import Literal

from pydantic import BaseModel, Field

EntityType = Literal[
    "Company", "Product", "Technology", "Facility", "Country", "Segment", "Regulation", "Person"
]

RelationType = Literal[
    "SUPPLIES",
    "MANUFACTURES_FOR",
    "COMPETES_WITH",
    "PRODUCES",
    "USES_TECHNOLOGY",
    "OPERATES",
    "LOCATED_IN",
    "HAS_SEGMENT",
    "SUBJECT_TO",
    "ACQUIRED",
    "LED_BY",
]

ALLOWED: dict[str, tuple[set[str], set[str]]] = {
    "SUPPLIES": ({"Company"}, {"Company"}),
    "MANUFACTURES_FOR": ({"Company"}, {"Company"}),
    "COMPETES_WITH": ({"Company"}, {"Company"}),
    "PRODUCES": ({"Company"}, {"Product"}),
    "USES_TECHNOLOGY": ({"Company", "Product"}, {"Technology"}),
    "OPERATES": ({"Company"}, {"Facility"}),
    "LOCATED_IN": ({"Facility", "Company"}, {"Country"}),
    "HAS_SEGMENT": ({"Company"}, {"Segment"}),
    "SUBJECT_TO": ({"Company", "Product"}, {"Regulation"}),
    "ACQUIRED": ({"Company"}, {"Company"}),
    "LED_BY": ({"Company"}, {"Person"}),
}

DEFINITIONS = {
    "SUPPLIES": "source sells components, materials, equipment or services to target (not manufacturing of target's own designs)",
    "MANUFACTURES_FOR": "source fabricates, packages or assembles chips that target designs",
    "COMPETES_WITH": "the text names source and target as competitors",
    "PRODUCES": "source designs or sells this product",
    "USES_TECHNOLOGY": "source relies on this technology or process (e.g. EUV, CoWoS, HBM, 3nm)",
    "OPERATES": "source owns or runs this fab, site or facility",
    "LOCATED_IN": "source facility or company headquarters is in this country",
    "HAS_SEGMENT": "source reports this business segment",
    "SUBJECT_TO": "source is affected by this law, regulation or export control",
    "ACQUIRED": "source bought target",
    "LED_BY": "source has this person as an executive officer",
}


class Entity(BaseModel):
    name: str = Field(description="The name exactly as written in the text")
    type: EntityType


class Relationship(BaseModel):
    source: str = Field(description="Name of the source entity, as written in the text")
    source_type: EntityType
    type: RelationType
    target: str = Field(description="Name of the target entity, as written in the text")
    target_type: EntityType
    confidence: float = Field(description="0.0 to 1.0: how explicitly the text states this")


class ChunkExtraction(BaseModel):
    entities: list[Entity]
    relationships: list[Relationship]
