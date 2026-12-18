from mcp.server.fastmcp import FastMCP

helper = FastMCP("alnoor-academy")

PRICES = {
    "python": 15000,
    "ai engineering": 40000,
    "web development": 25000,
}


@helper.tool()
def get_course_price(course_name: str) -> str:
    """Get the price of a course at Al-Noor Academy.
    Courses: Python, AI Engineering, Web Development."""
    key = course_name.strip().lower()
    if key in PRICES:
        return f"{PRICES[key]} rupees"
    return "Course not found"


@helper.tool()
def list_courses() -> str:
    """List all courses offered by Al-Noor Academy with their prices."""
    return "; ".join(f"{name.title()}: {price} rupees" for name, price in PRICES.items())


@helper.tool()
def get_class_timing() -> str:
    """Get the class timing at Al-Noor Academy."""
    return "Monday to Friday, 4 PM to 7 PM. Closed on Saturday and Sunday."


if __name__ == "__main__":
    helper.run()