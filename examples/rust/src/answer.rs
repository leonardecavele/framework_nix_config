pub fn doubled(value: i32) -> i32 {
    value * 2
}

#[cfg(test)]
mod tests {
    use super::doubled;

    #[test]
    fn positive() {
        assert_eq!(doubled(21), 42);
    }

    #[test]
    fn negative() {
        assert_eq!(doubled(-3), -6);
    }
}
