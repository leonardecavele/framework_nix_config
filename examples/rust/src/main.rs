mod answer;

fn main() {
    let value = answer::doubled(21);
    assert_eq!(value, 42);
    println!("{value}");
}
