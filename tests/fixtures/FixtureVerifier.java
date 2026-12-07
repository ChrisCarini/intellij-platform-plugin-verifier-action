public class FixtureVerifier {
    public static void main(String[] args) {
        for (String arg : args) {
            System.out.println(arg);
        }
        System.out.println(System.getenv().getOrDefault("TEST_VERIFIER_MESSAGE", "Verification complete"));
        System.err.println("Diagnostic from verifier stderr");
        System.exit(Integer.parseInt(System.getenv().getOrDefault("TEST_VERIFIER_EXIT", "0")));
    }
}
