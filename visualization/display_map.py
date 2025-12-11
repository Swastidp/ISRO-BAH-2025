"""
Map-based TCC visualization with coastlines.
Displays satellite imagery with geographic features and TCC overlays.
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from matplotlib.colors import ListedColormap, hsv_to_rgb
from matplotlib.patches import Circle
from pyproj import Proj, Transformer, Geod
import numpy as np
import h5py


def display_on_map(results, file_path, save_path=None):
    """
    Display TCC detection results on a map with coastlines.
    
    Args:
        results: Dictionary from detect_tcc() containing detection data
        file_path: Path to the original HDF5 file for projection info
        save_path: Optional path to save the visualization
    """
    tir1_bt = results["tir1_bt"]
    merged_masks = results["mask"]
    final_tccs = results["final_tccs"]
    conv_centroids = results["conv_centroids"]
    geo_centroids = results["geo_centroids"]

    # Load projection and coordinates
    with h5py.File(file_path, "r") as f:
        x = f["X"][:]
        y = f["Y"][:]
        proj_info = f["/Projection_Information"].attrs
        lon_0 = proj_info["longitude_of_projection_origin"][0]
        a = proj_info["semi_major_axis"][0]
        b = proj_info["semi_minor_axis"][0]

    mercator_proj = Proj(proj="merc", lat_ts=0, lon_0=lon_0, a=a, b=b)
    transformer = Transformer.from_proj(mercator_proj, "epsg:4326", always_xy=True)
    X, Y = np.meshgrid(x, y)
    Lon, Lat = transformer.transform(X, Y)

    # Use native satellite resolution
    height, width = tir1_bt.shape
    dpi = 100
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])  # Full viewport, no margins

    # Base layer - satellite image in pixel coordinates
    ax.imshow(tir1_bt, cmap="gray", origin='upper', extent=[0, width, height, 0])

    # Function to convert lat/lon to pixel coordinates
    def latlon_to_pixel(lat, lon):
        distances = np.sqrt((Lat - lat)**2 + (Lon - lon)**2)
        min_idx = np.unravel_index(np.argmin(distances), Lat.shape)
        return min_idx[1], min_idx[0]  # return x, y in pixel coordinates

    # Add coastlines by converting geographic features to pixel coordinates
    temp_fig = plt.figure(figsize=(1, 1))
    temp_ax = plt.axes(projection=ccrs.PlateCarree())
    temp_ax.set_extent([Lon.min(), Lon.max(), Lat.min(), Lat.max()], crs=ccrs.PlateCarree())
    
    # Get coastline geometries
    coastlines = cfeature.COASTLINE.with_scale('110m')
    for geometry in coastlines.geometries():
        coords = list(geometry.coords)
        if len(coords) > 1:
            pixel_coords_x = []
            pixel_coords_y = []
            for lon_pt, lat_pt in coords:
                if (Lat.min() <= lat_pt <= Lat.max() and 
                    Lon.min() <= lon_pt <= Lon.max()):
                    px, py = latlon_to_pixel(lat_pt, lon_pt)
                    pixel_coords_x.append(px)
                    pixel_coords_y.append(py)
            
            if len(pixel_coords_x) > 1:
                ax.plot(pixel_coords_x, pixel_coords_y, color='black', linewidth=0.8)
    
    plt.close(temp_fig)

    # TCC overlays in pixel coordinates
    num_clusters = len(merged_masks)
    if num_clusters > 0:
        hues = np.linspace(0, 1, num_clusters, endpoint=False)
        colors = [hsv_to_rgb([h, 1, 1]) for h in hues]

        for i, mask in enumerate(merged_masks):
            overlay = np.ma.masked_where(~mask, mask)
            ax.imshow(overlay, cmap=ListedColormap([colors[i]]), alpha=0.4, 
                     origin='upper', extent=[0, width, height, 0])

            # Convective centroid (yellow dot) and red circle
            try:
                main_idx = final_tccs[i][0]
                cy, cx = conv_centroids[main_idx]
                cy, cx = int(cy), int(cx)

                if 0 <= cy < height and 0 <= cx < width:
                    # Yellow dot at exact pixel coordinates
                    ax.plot(cx, cy, "yo", markersize=5, clip_on=True)

                    # Red circle in pixel coordinates (1200km radius)
                    centroid_lat = Lat[cy, cx]
                    centroid_lon = Lon[cy, cx]
                    
                    # Create 1200km circle in lat/lon then convert to pixels
                    geod = Geod(ellps="WGS84")
                    azimuths = np.linspace(0, 360, 361)
                    distances = np.full_like(azimuths, 1200 * 1000)
                    lons_circle, lats_circle, _ = geod.fwd(
                        np.full_like(azimuths, centroid_lon),
                        np.full_like(azimuths, centroid_lat),
                        azimuths, distances
                    )
                    
                    # Convert circle to pixel coordinates
                    circle_x, circle_y = [], []
                    for lat_c, lon_c in zip(lats_circle, lons_circle):
                        if (Lat.min() <= lat_c <= Lat.max() and 
                            Lon.min() <= lon_c <= Lon.max()):
                            px, py = latlon_to_pixel(lat_c, lon_c)
                            circle_x.append(px)
                            circle_y.append(py)
                    
                    if len(circle_x) > 10:  # Only draw if we have enough points
                        ax.plot(circle_x, circle_y, color="red", linewidth=1.2)

            except (IndexError, TypeError):
                continue

            # Geometric centroid (green dot) - larger
            if i < len(geo_centroids):
                gcy, gcx = geo_centroids[i]
                ax.plot(float(gcx), float(gcy), 'go', markersize=10,
                        markerfacecolor='lime', markeredgecolor='green', clip_on=True)

    # Set exact limits and remove axes
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    ax.axis("off")

    if save_path:
        plt.savefig(save_path, dpi=dpi, bbox_inches='tight', pad_inches=0)
        plt.close(fig)
    else:
        plt.show()
