package dev.shopcore.platform.common;

import java.net.URI;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** RFC 9457 problem responses; never leaks stack traces or internal identifiers. */
@RestControllerAdvice
public class ApiExceptionHandler {

    @ExceptionHandler(Errors.NotFound.class)
    public ProblemDetail notFound(Errors.NotFound e) {
        return problem(HttpStatus.NOT_FOUND, "not-found", e.getMessage());
    }

    @ExceptionHandler(Errors.Conflict.class)
    public ProblemDetail conflict(Errors.Conflict e) {
        return problem(HttpStatus.CONFLICT, "conflict", e.getMessage());
    }

    @ExceptionHandler(Errors.BusinessRule.class)
    public ProblemDetail rule(Errors.BusinessRule e) {
        return problem(HttpStatus.UNPROCESSABLE_ENTITY, e.code(), e.getMessage());
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ProblemDetail invalid(MethodArgumentNotValidException e) {
        String detail = e.getBindingResult().getFieldErrors().stream()
                .map(f -> f.getField() + " " + f.getDefaultMessage()).findFirst().orElse("invalid request");
        return problem(HttpStatus.BAD_REQUEST, "invalid-request", detail);
    }

    private static ProblemDetail problem(HttpStatus status, String code, String detail) {
        ProblemDetail p = ProblemDetail.forStatusAndDetail(status, detail);
        p.setType(URI.create("urn:shopcore:" + code));
        p.setTitle(code);
        return p;
    }
}
