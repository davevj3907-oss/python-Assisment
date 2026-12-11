"""Verification script for the haversine distance utility."""
from listings.utils import haversine


def main():
    # Ahmedabad to Vadodara
    dist_amd_vad = haversine(23.0225, 72.5714, 22.3072, 73.1812)
    print(f"Ahmedabad -> Vadodara: {dist_amd_vad:.2f} km")
    assert 95 <= dist_amd_vad <= 115, f"Expected 95-115 km, got {dist_amd_vad}"

    # Same-point check
    dist_same = haversine(23.0225, 72.5714, 23.0225, 72.5714)
    print(f"Same point: {dist_same:.2f} km")
    assert dist_same == 0, f"Expected 0 km, got {dist_same}"

    print("All haversine tests passed.")


if __name__ == '__main__':
    main()
