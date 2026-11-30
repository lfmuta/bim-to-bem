"""
Ground contact of slabs on grade with the EnergyPlus finite difference ground model (Site:GroundDomain:Slab), as in
the reference university model (04_UNIVERSITY.idf). OpenStudio has no object for this model, so it is added to the
translated IDF workspace: floors with the "Ground" boundary condition are linked to the ground domain through a
SurfaceProperty:OtherSideConditionsModel of type GroundCoupledSurface. Without it, EnergyPlus uses a constant
ground temperature for these floors.
"""
import logging

import openstudio

OSCM_NAME = "ground_coupled_oscm"
GROUND_OBJECTS = [
    """SurfaceProperty:OtherSideConditionsModel,
    ground_coupled_oscm,     !- Name
    GroundCoupledSurface;    !- Type of Modeling""",
    """Site:GroundTemperature:Undisturbed:FiniteDifference,
    groundtemp_finitediff,   !- Name
    1,                       !- Soil Thermal Conductivity {W/m-K}
    1250,                    !- Soil Density {kg/m3}
    1200,                    !- Soil Specific Heat {J/kg-K}
    30,                      !- Soil Moisture Content Volume Fraction {percent}
    50,                      !- Soil Moisture Content Volume Fraction at Saturation {percent}
    0.4;                     !- Evapotranspiration Ground Cover Parameter {dimensionless}""",
    """Site:GroundDomain:Slab,
    grounddomain_slab,       !- Name
    10,                      !- Ground Domain Depth {m}
    1,                       !- Aspect Ratio
    5,                       !- Perimeter Offset {m}
    1,                       !- Soil Thermal Conductivity {W/m-K}
    1250,                    !- Soil Density {kg/m3}
    1200,                    !- Soil Specific Heat {J/kg-K}
    30,                      !- Soil Moisture Content Volume Fraction {percent}
    50,                      !- Soil Moisture Content Volume Fraction at Saturation {percent}
    Site:GroundTemperature:Undisturbed:FiniteDifference,  !- Undisturbed Ground Temperature Model Type
    groundtemp_finitediff,   !- Undisturbed Ground Temperature Model Name
    0.4,                     !- Evapotranspiration Ground Cover Parameter
    ground_coupled_oscm,     !- Slab Boundary Condition Model Name
    OnGrade,                 !- Slab Location
    ,                        !- Slab Material Name
    No,                      !- Horizontal Insulation
    ,                        !- Horizontal Insulation Material Name
    Full,                    !- Horizontal Insulation Extents
    ,                        !- Perimeter Insulation Width {m}
    No,                      !- Vertical Insulation
    ,                        !- Vertical Insulation Material Name
    ,                        !- Vertical Insulation Depth {m}
    Timestep,                !- Simulation Timestep
    1.6,                     !- Geometric Mesh Coefficient
    6;                       !- Mesh Density Parameter""",
]


def apply_slab_ground_domain(workspace):
    """Links the floors on the ground to the slab ground domain. Returns the number of floors linked."""
    surface_type = openstudio.IddObjectType("BuildingSurface:Detailed")
    floors = []
    for surface in workspace.getObjectsByType(surface_type):
        idd = surface.iddObject()
        kind = surface.getString(idd.getFieldIndex("Surface Type").get()).get()
        boundary = surface.getString(idd.getFieldIndex("Outside Boundary Condition").get()).get()
        if kind.lower() == "floor" and boundary.lower() == "ground":
            floors.append(surface)
    if not floors:
        return 0
    for text in GROUND_OBJECTS:
        workspace.addObject(openstudio.IdfObject.load(text).get())
    for surface in floors:
        idd = surface.iddObject()
        surface.setString(idd.getFieldIndex("Outside Boundary Condition").get(), "OtherSideConditionsModel")
        surface.setString(idd.getFieldIndex("Outside Boundary Condition Object").get(), OSCM_NAME)
    logging.info(f"Slab ground domain applied to {len(floors)} floors on the ground")
    return len(floors)
