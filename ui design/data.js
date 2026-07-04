/**
 * data.js
 * Product Catalogue
 */

const userProfile = {
  id: "u_001",
  name: "Kishore",
  email: "kishore@example.com",
  interactions: { clicked: 5, ignored: 2, rejected: 0 },
  returnRate: 0.02,
};

const products = [
  {
    id: 1,
    name: "George Men's Classic Pique Polo Shirt, S-3XL",
    brand: "George",
    size: ["S", "M", "L", "XL", "2XL", "3XL"],
    material: "cotton",
    price: 1200.00,
    imageUrl: "assets/images/polo.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 87
  },
  {
    id: 2,
    name: "Louis Philippe Men's Formal Solid Shirt",
    brand: "Louis Philippe",
    size: ["39", "40", "42", "44"],
    material: "cotton",
    price: 1800.00,
    imageUrl: "assets/images/louisphilippe.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 91
  },
  {
    id: 3,
    name: "Time and Tru Women's Flutter Sleeve Summer Dress",
    brand: "Time and Tru",
    size: ["XS", "S", "M", "L", "XL"],
    material: "cotton",
    price: 1600.00,
    imageUrl: "assets/images/dress.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 78
  },
  {
    id: 4,
    name: "Athletic Works Men's Fleece Pullover Hoodie",
    brand: "Athletic Works",
    size: ["S", "M", "L", "XL", "2XL"],
    material: "polyester",
    price: 1200.00,
    imageUrl: "assets/images/hoodie.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 93
  },
  {
    id: 5,
    name: "George Men's Unstructured Suit Separates Blazer",
    brand: "George",
    size: ["38R", "40R", "42R", "44R"],
    material: "linen",
    price: 3800.00,
    imageUrl: "assets/images/blazer.png",
    inStock: true,
    confidenceScore: 62
  },
  {
    id: 6,
    name: "Peter England Men's Checked Casual Shirt",
    brand: "Peter England",
    size: ["38", "39", "40", "42", "44+"],
    material: "cotton",
    price: 1500.00,
    imageUrl: "assets/images/peter_england_shirt.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 95
  },
  {
    id: 7,
    name: "Calvin Klein Women's Plain Sheath Dress",
    brand: "Calvin Klein",
    size: ["XS", "S", "M", "L", "XL"],
    material: "polyester",
    price: 4500.00,
    imageUrl: "assets/images/ck_dress.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 89
  },
  {
    id: 8,
    name: "No Boundaries Men's Baggy Jeans Pant",
    brand: "No Boundaries",
    size: ["30x30", "32x30", "34x32", "36x32"],
    material: "denim",
    price: 1800.00,
    imageUrl: "assets/images/baggy_jeans.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 84
  },
  {
    id: 9,
    name: "Free Assembly Men's Oversized Cotton T-Shirt",
    brand: "Free Assembly",
    size: ["S", "M", "L", "XL", "XXL"],
    material: "cotton",
    price: 900.00,
    imageUrl: "assets/images/oversized_tshirt.png",
    inStock: true,
    category: "Clothing",
    confidenceScore: 96
  }
];

const prefOptions = {
  size: ["XS", "S", "M", "L", "XL", "XXL"],
  material: ["cotton", "linen", "denim", "polyester", "wool"],
};
