package dev.shopcore.messaging;

import java.net.URI;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/**
 * The company-wide error format (RFC 9457 problem details). A convention, not a domain model:
 * every service raises {@link Problem} with its own codes.
 */
public final class Problems {
    private Problems() {
    }

    public static class Problem extends RuntimeException {
        private final int status;
        private final String code;

        public Problem(int status, String code, String detail) {
            super(detail);
            this.status = status;
            this.code = code;
        }

        public static Problem notFound(String what, Object id) {
            return new Problem(404, "not-found", what + " " + id + " not found");
        }

        public static Problem conflict(String detail) {
            return new Problem(409, "conflict", detail);
        }

        public static Problem rule(String code, String detail) {
            return new Problem(422, code, detail);
        }
    }

    @RestControllerAdvice
    public static class Advice {
        @ExceptionHandler(Problem.class)
        ProblemDetail problem(Problem e) {
            return detail(e.status, e.code, e.getMessage());
        }

        @ExceptionHandler(ServiceClients.RemoteProblem.class)
        ProblemDetail remote(ServiceClients.RemoteProblem e) {
            return detail(e.status(), e.code(), e.getMessage());
        }

        @ExceptionHandler(MethodArgumentNotValidException.class)
        ProblemDetail invalid(MethodArgumentNotValidException e) {
            String d = e.getBindingResult().getFieldErrors().stream()
                    .map(f -> f.getField() + " " + f.getDefaultMessage()).findFirst().orElse("invalid request");
            return detail(400, "invalid-request", d);
        }

        private static ProblemDetail detail(int status, String code, String text) {
            ProblemDetail p = ProblemDetail.forStatusAndDetail(HttpStatus.valueOf(status), text);
            p.setType(URI.create("urn:shopcore:" + code));
            p.setTitle(code);
            return p;
        }
    }
}
