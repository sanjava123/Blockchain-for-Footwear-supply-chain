const orbitImages = [
    '/static/img/shoe1.jpg',
    '/static/img/shoe2.jpg',
    '/static/img/shoe3.jpg',
    '/static/img/shoe4.jpg'
];

const TOTAL_IMAGES = 24;
const RADIUS = 380;
const SPEED = 0.004;

const container = document.getElementById("orbit-container");

let orbits = [];

// Create images
for (let i = 0; i < TOTAL_IMAGES; i++) {
    const img = document.createElement("img");
    img.src = orbitImages[i % orbitImages.length];
    img.className = "orbit-img";

    container.appendChild(img);

    orbits.push({
        angle: i * (2 * Math.PI / TOTAL_IMAGES),
        element: img
    });
}

// Animate orbit
function animate() {
    orbits.forEach(o => {
        o.angle += SPEED;

        const x = Math.cos(o.angle) * RADIUS;
        const y = Math.sin(o.angle) * RADIUS;

        o.element.style.left = `calc(50% + ${x}px)`;
        o.element.style.top = `calc(50% + ${y}px)`;

        // IMAGE REMAINS UPRIGHT
        o.element.style.transform = "translate(-50%, -50%)";
    });

    requestAnimationFrame(animate);
}

animate();
