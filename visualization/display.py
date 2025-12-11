"""
Simple TCC visualization without map background.
Displays satellite imagery with TCC overlays and centroids.
"""

def displaywithcirclenomap(results, save_path=None):
    """
    Display TCC detection results on satellite imagery without map.
    
    Args:
        results: Dictionary from detect_tcc() containing detection data
        save_path: Optional path to save the visualization
    """
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap, hsv_to_rgb
    from matplotlib.patches import Circle
    import numpy as np

    KM_PER_PIXEL = 4
    RADIUS_PIXELS = int(1200 / KM_PER_PIXEL)

    tir1_bt = results["tir1_bt"]
    merged_masks = results["mask"]
    final_tccs = results["final_tccs"]
    conv_centroids = results["conv_centroids"]
    geo_centroids = results["geo_centroids"]

    height, width = tir1_bt.shape  # Expected to be (1616, 1618)

    dpi = 100
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1])  # Full-viewport image

    # Base grayscale image
    ax.imshow(tir1_bt, cmap='gray', origin='upper')
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)

    # Generate distinct colors for overlays
    num_clusters = len(merged_masks)
    hues = np.linspace(0, 1, num_clusters, endpoint=False)
    colors = [hsv_to_rgb([h, 1, 1]) for h in hues]

    for i in range(num_clusters):
        mask = merged_masks[i]
        overlay = np.ma.masked_where(~mask, mask)
        ax.imshow(overlay, cmap=ListedColormap([colors[i]]), alpha=0.4, origin='upper')

        # Convective centroid (yellow dot) and red radius
        try:
            main_idx = final_tccs[i][0]
            cy, cx = conv_centroids[main_idx]
            ax.plot(float(cx), float(cy), 'yo', markersize=4, clip_on=True)
            circle = Circle((cx, cy), RADIUS_PIXELS, edgecolor='red',
                            facecolor='none', linewidth=1.5, clip_on=True)
            ax.add_patch(circle)
        except (IndexError, TypeError):
            continue

        # Geometric centroid (green dot)
        if i < len(geo_centroids):
            gcy, gcx = geo_centroids[i]
            ax.plot(float(gcx), float(gcy), 'go', markersize=10,
                    markerfacecolor='lime', markeredgecolor='green', clip_on=True)

    ax.axis("off")
    if save_path:
        fig.savefig(save_path, dpi=dpi, bbox_inches='tight', pad_inches=0)
    plt.close(fig)
