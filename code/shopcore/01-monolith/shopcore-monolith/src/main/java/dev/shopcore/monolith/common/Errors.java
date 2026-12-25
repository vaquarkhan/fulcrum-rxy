package dev.shopcore.monolith.common;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

/** Domain exceptions mapped to HTTP status codes by {@link ApiExceptionHandler}. */
public final class Errors {
    private Errors() {
    }

    @ResponseStatus(HttpStatus.NOT_FOUND)
    public static class NotFound extends RuntimeException {
        public NotFound(String what, Object id) {
            super(what + " " + id + " not found");
        }
    }

    @ResponseStatus(HttpStatus.CONFLICT)
    public static class Conflict extends RuntimeException {
        public Conflict(String message) {
            super(message);
        }
    }

    /** A request that is well formed but breaks a business rule (empty cart, declined card, ...). */
    @ResponseStatus(HttpStatus.UNPROCESSABLE_ENTITY)
    public static class BusinessRule extends RuntimeException {
        private final String code;

        public BusinessRule(String code, String message) {
            super(message);
            this.code = code;
        }

        public String code() {
            return code;
        }
    }
}
